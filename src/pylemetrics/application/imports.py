"""Preview, resolve and commit historical evidence without touching live state."""
from copy import deepcopy
from datetime import datetime,timezone
import hashlib
import json
from uuid import uuid4
from zoneinfo import ZoneInfo
from pylemetrics.domain.importing import FIELDS,METHOD,cell,value,mapping,validate_mapping,chronology,source_flags
from pylemetrics.engineering.measurements import decimal,convert,movement,summary,change,calibrated

def digest(value):return hashlib.sha256(json.dumps(value,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
def serial(value):return None if value is None else str(value)

class ImportService:
    def __init__(self,projects,files):self.projects=projects;self.files=files;self.previews={}

    def read(self,path):return self.files.read(path)
    def default_mapping(self,source,adapter,sheet=None):return mapping(source,adapter,sheet)
    def existing(self):return self.projects.records('historical_import')
    def headers(self):return self.projects.record_headers('historical_import')
    def duplicate_context(self):return self.projects.require().import_duplicate_index()

    def preview(self,source,adapter,config,options,amendments=None,decisions=None):
        """Pure work against captured inputs; safe to run on the import worker."""
        source=deepcopy(source);options=deepcopy(options);amendments=deepcopy(amendments or {});decisions=deepcopy(decisions or {})
        count=int(options.get('gauge_count',4));validate_mapping(source,config,count)
        ZoneInfo(options['timezone'])
        if options.get('date_format','iso') not in ('iso','dmy','mdy'):raise ValueError('Choose explicit source date order')
        for key,default in (('load_unit','kN'),('pressure_unit','bar'),('gauge_unit','mm')):
            convert(None,options[key],default)
        if options.get('convention') not in ('absolute','zero_referenced'):raise ValueError('Confirm original gauge convention')
        if options.get('positive_direction') not in ('up','down'):raise ValueError('Confirm gauge direction')
        if len(options.get('baselines_mm',[]))!=count:raise ValueError('Provide one baseline or explicit missing value per gauge')
        if options.get('allow_reduced') and not options.get('reduced_policy','').strip():raise ValueError('Document the reduced-channel policy')
        existing=deepcopy(options.pop('_existing',[]));seen={};seen_sources={}
        for batch in existing:
            for row in batch['data']['rows']:
                if row['status']=='accepted':seen.setdefault(row['duplicate_key'],[]).append(batch['id']+'/'+row['key'])
                if row['status']=='accepted':seen_sources.setdefault(batch['data']['source']['sha256']+'/'+row['key'],[]).append(batch['id']+'/'+row['key'])
        flags=source_flags(source,adapter,config);rows=[];previous=None;previous_mean=None;group_load=None;group_first=None;group_key=None;group_used=None
        sheet=config['sheet'];columns=config['columns']
        for number in range(int(config['start']),int(config['end'])+1):
            key=f'{sheet}!{number}'
            evidence={field:cell(source,sheet,f'{col}{number}') for field,col in columns.items() if col}
            if not any(c['value'] not in (None,'') or c['formula'] for c in evidence.values()):continue
            raw={field:c.get('value') for field,c in evidence.items()}
            row=dict(key=key,source_row=number,sheet=sheet,evidence=evidence,original=deepcopy(raw),values=raw,warnings=[],errors=[],amendments=[])
            for amendment in amendments.get(key,[]):
                if not amendment.get('author','').strip() or not amendment.get('reason','').strip():raise ValueError('Amendment author and reason required')
                changes=amendment['changes']
                if set(changes)-set((*FIELDS,*(f'g{i}' for i in range(1,count+1)))):raise ValueError('Unsupported amendment field')
                row['amendments'].append(dict(amendment,before={k:raw.get(k) for k in changes}))
                raw.update(changes)
            try:
                for field,c in evidence.items():
                    if field not in {k for a in row['amendments'] for k in a['changes']}:
                        if field in ('mean','differential'):
                            try:value(c)
                            except ValueError as error:row['warnings'].append(f'{field}: preserved source error/quarantined formula: {error}')
                        else:value(c)
                    if c.get('formula') and c.get('cached') in (None,''):row['warnings'].append(f'{field}: formula cache missing; formula is preserved and never executed')
                load_unit=raw.get('load_unit') or options['load_unit'];pressure_unit=raw.get('pressure_unit') or options['pressure_unit'];gauge_unit=raw.get('gauge_unit') or options['gauge_unit']
                if any(raw.get(k) and raw[k]!=options[k] for k in ('load_unit','pressure_unit','gauge_unit')):
                    row['warnings'].append('SOURCE_UNIT_CONFLICT: row unit differs from declared import settings; explicit row units retained')
                load=convert(raw.get('load'),load_unit,'kN');pressure=decimal(raw.get('pressure'));convert(pressure,pressure_unit,'bar')
                calculated=None;calibration=options.get('calibration')
                if calibration and pressure is not None:
                    calibrated_load,unit,outside=calibrated(pressure,pressure_unit,calibration['data']);calculated=convert(calibrated_load,unit,'kN')
                    if outside:row['warnings'].append('CALIBRATION_RANGE: outside declared calibration range')
                    if load is not None and calculated!=load:row['warnings'].append('PRESSURE_LOAD_CONFLICT: declared measured load differs from frozen pressure calibration; neither overwritten')
                if pressure is not None and not calibration:row['warnings'].append('CALIBRATION_MISSING: pressure retained; no load inferred')
                if load is None:row['warnings'].append('LOAD_MISSING: no actual load inferred from target')
                values=[movement(raw.get(f'g{i+1}'),options['baselines_mm'][i],options['convention'],options['positive_direction'],gauge_unit) for i in range(count)]
                result=summary(values,options.get('allow_reduced',False),options.get('reduced_policy',''))
                if any(v is None for v in values):row['warnings'].append('MISSING_CHANNELS_BASELINES: missing is not zero; mean requires all channels or documented reduced policy')
                if not any(v is not None for v in values):row['warnings'].append('NO_VALID_MOVEMENT: preserved raw evidence; derived mean unavailable')
                timestamp,local,warnings=chronology(raw.get('date'),raw.get('time'),source['epoch'],options['timezone'],previous,options.get('date_format','iso'))
                row['warnings']+=warnings
                if local:previous=local
                try:original_mean=decimal(raw.get('mean'))
                except ValueError:original_mean=None;row['warnings'].append('SOURCE_MEAN_UNREADABLE: source text/error retained; mean recalculated only from valid channels')
                try:original_difference=decimal(raw.get('differential'))
                except ValueError:original_difference=None;row['warnings'].append('SOURCE_DIFFERENTIAL_UNREADABLE: original retained')
                if original_mean is not None and result['mean'] is not None and original_mean!=result['mean']:
                    row['warnings'].append('SOURCE_MEAN_DIFFERS: source hardcoded/cached mean differs from exact raw-channel mean')
                if original_difference is not None:row['warnings'].append('SOURCE_DIFFERENTIAL: source endpoint/rounded/sign definition retained; exact adjacent signed change is separately labelled')
                if load!=group_load:group_load=load;group_first=None;group_key=None;group_used=None
                if load is not None and group_first is None and result['mean'] is not None:
                    group_first=result['mean'];group_key=key;group_used=result['used']
                stage_change=change(result['mean'],group_first) if load is not None and group_used==result['used'] else None
                row.update(acquired_at=timestamp,chronology='absolute source date/time' if timestamp else 'uncertain; no absolute chronology asserted',
                    movements_mm=[serial(v) for v in values],mean_mm=serial(result['mean']),spread_mm=serial(result['spread']),used=result['used'],denominator=result['denominator'],
                    actual_load_kn=serial(load),calculated_load_kn=serial(calculated),pressure=serial(pressure),pressure_unit=pressure_unit,
                    source_mean=raw.get('mean'),source_differential=raw.get('differential'),adjacent_change_mm=serial(change(result['mean'],previous_mean)),
                    contiguous_load_change_mm=serial(stage_change),comparison_source_row=group_key,
                    differential_definition='signed difference from preceding source row with a valid derived mean; not stage creep',method_version=METHOD)
                if result['mean'] is not None:previous_mean=result['mean']
            except (ValueError,TypeError,KeyError) as error:row['errors'].append(str(error))
            row['duplicate_key']=digest(dict(observation_id=raw['observation_id'])) if raw.get('observation_id') else digest(dict(date=raw.get('date'),time=raw.get('time'),load=raw.get('load'),gauges=[raw.get(f'g{i}') for i in range(1,count+1)]))
            duplicates=list(dict.fromkeys(seen.get(row['duplicate_key'],[])+seen_sources.get(source['sha256']+'/'+key,[])));row['duplicates']=duplicates
            choice=decisions.get(key,{})
            row['decision']=choice
            if not any(raw.get(k) not in (None,'') for k in ('time','load',*(f'g{i}' for i in range(1,count+1)))):
                row['status']='excluded';row['decision']=dict(action='exclude',reason='Adapter/mapping context row without observation fields; preserved for review')
            elif row['errors']:row['status']='rejected'
            elif choice.get('action')=='exclude':
                if not choice.get('reason','').strip():raise ValueError('Document each excluded row')
                row['status']='excluded'
            elif duplicates and choice.get('action')!='keep':row['status']='duplicate unresolved'
            elif duplicates and not choice.get('reason','').strip():raise ValueError('Document why a duplicate is retained')
            else:row['status']='accepted'
            seen.setdefault(row['duplicate_key'],[]).append(key);rows.append(row)
        if not rows:raise ValueError('No observations in mapped range')
        if adapter=='Arowojobe':
            field={(decimal(r.get('actual_load_kn')),decimal(r.get('mean_mm'))) for r in rows if not r['errors']}
            mismatches=[]
            for name in source['sheets']:
                if name.replace(' ','').lower()=='loadvsettlement':
                    for n in range(6,24):
                        try:
                            load=decimal(cell(source,name,f'M{n}')['value']);mean=decimal(cell(source,name,f'N{n}')['value'])
                            if load is not None and mean is not None and (load,mean) not in field:mismatches.append(f'{name}!M{n}:N{n}')
                        except ValueError:pass
            if mismatches:flags.append(dict(code='FIELD_CHART_DATA_MISMATCH',references=mismatches,message='Chart load/settlement pairs are absent from the derived field record; no automatic identity association or substitution'))
        # A reversal casts doubt on the sequence, including following rows; no silent date repair.
        if any(any('TIME_REVERSED' in w for w in r['warnings']) for r in rows):
            for r in rows:
                if not r['errors']:r.update(acquired_at=None,chronology='uncertain sequence; reversed source chronology requires reviewed amendments')
        return dict(name='Historical import '+source['name'],source=source,adapter=adapter,mapping=deepcopy(config),options=options,rows=rows,flags=flags,
                    amendments=amendments,decisions=decisions,method_version=METHOD,physical_events=[],standard_conformity='not evaluated')

    def prepare(self,source,adapter,config,options,amendments=None,decisions=None):
        options=dict(options,_existing=self.duplicate_context())
        result=self.preview(source,adapter,config,options,amendments,decisions)
        result['existing_versions']=[(r['id'],r['version']) for r in self.headers()]
        return result

    def remember(self,preview,path):
        token=str(uuid4());self.previews.clear();self.previews[token]=(deepcopy(preview),str(path));return token

    def commit(self,token,test_id,author,review_note,uncertainty_note='',settings_confirmed=False):
        work,publish=self.commit_tasks(token,test_id,author,review_note,uncertainty_note,settings_confirmed)
        return publish(work())

    def commit_tasks(self,token,test_id,author,review_note,uncertainty_note='',settings_confirmed=False):
        store=self.projects.require()
        if token not in self.previews:raise ValueError('Preview expired; validate again')
        frozen,path=self.previews[token]
        if not author.strip() or not review_note.strip():raise ValueError('Operator and discrepancy review acknowledgement required')
        if not settings_confirmed:raise ValueError('Confirm mapped identity, units, gauge convention and calibration before import')
        if not any(t['id']==test_id for t in self.projects.records('test')):raise ValueError('Select a saved target test; source identity is not silently adopted')
        def work():
            preview=deepcopy(frozen)
            if any(r['status']=='duplicate unresolved' for r in preview['rows']):raise ValueError('Resolve each duplicate explicitly')
            if not any(r['status']=='accepted' for r in preview['rows']):raise ValueError('No valid included rows')
            if any(r['status']=='accepted' and not r.get('acquired_at') for r in preview['rows']) and not uncertainty_note.strip():
                raise ValueError('Record explicit historical chronology uncertainty or amend with real dates')
            self.files.verify(path,preview['source']['sha256'])
            preview.update(test_id=test_id,author=author.strip(),review_note=review_note,uncertainty_note=uncertainty_note,
                       settings_confirmed=True,entered_at=datetime.now(timezone.utc).isoformat(),name=preview['name']+' / '+token[:8])
            return store.prepare_import(path,preview,author.strip(),token,preview['existing_versions'])
        def publish(prepared):
            result=store.publish_import(prepared)
            self.previews.pop(token,None)
            return result
        return work,publish

    def amend(self,batch_id,row_key,changes,author,reason):
        store=self.projects.require();batch=next(b for b in self.existing() if b['id']==batch_id)
        data=batch['data'];amendments=deepcopy(data['amendments'])
        if row_key not in {r['key'] for r in data['rows']}:raise ValueError('Unknown historical row')
        amendments.setdefault(row_key,[]).append(dict(changes=changes,author=author,reason=reason,entered_at=datetime.now(timezone.utc).isoformat()))
        preview=self.preview(data['source'],data['adapter'],data['mapping'],dict(data['options'],_existing=[b for b in self.existing() if b['id']!=batch_id]),amendments,data['decisions'])
        if any(r['errors'] for r in preview['rows'] if r['key']==row_key):raise ValueError('Amendment is invalid; original revision retained')
        if any(r['status']=='duplicate unresolved' for r in preview['rows']):raise ValueError('Amendment would introduce an unresolved duplicate; original revision retained')
        preview.update({k:data[k] for k in ('name','test_id','author','review_note','uncertainty_note','settings_confirmed','entered_at','attachment_id')})
        zone=data['options']['timezone'];now=datetime.now(timezone.utc).isoformat()
        if not author.strip() or not reason.strip():raise ValueError('Amendment author and reason required')
        return store.save('historical_import',preview,author,batch_id,batch['version'],reason,now,now,zone)

    def export(self,preview,format,destination):
        rows=[r for r in preview['rows'] if r['status']!='accepted']
        data=self.files.export(rows,format,dict(source_sha256=preview['source']['sha256'],source_name=preview['source']['name'],method=METHOD))
        self.projects.require().export_bytes(data,destination)

    def save_template(self,format,destination):self.projects.require().export_bytes(self.files.template(format),destination)
