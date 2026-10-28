"""Opt-in, read-only adapter check. Never copies originals or writes client rows."""
import argparse
from decimal import Decimal
from pathlib import Path
from pylemetrics.application.imports import ImportService
from pylemetrics.infrastructure.import_files import ImportFiles

def main():
    parser=argparse.ArgumentParser();parser.add_argument('source_directory',type=Path);args=parser.parse_args()
    importer=ImportService(None,ImportFiles())
    opts=dict(timezone='Africa/Lagos',date_format='iso',gauge_count=4,load_unit='kN',pressure_unit='bar',gauge_unit='mm',
        convention='zero_referenced',positive_direction='down',baselines_mm=[None]*4,allow_reduced=False,reduced_policy='')
    references=[('Arowojobe','Arowojobe PLT Field Data Sheet.xlsx','8695c406ed18306a7fde617e70fecf5fdf7f5969c54349b013c617ca2be53b23'),
                ('CHARVET','CHARVET PLT.xlsx','a7e2bc6891cde637cab241338dc03ee9f296e0fe2da01dba76d228cc27c7a7ce')]
    for adapter,name,checksum in references:
        source=importer.read(args.source_directory/name);assert source['sha256']==checksum,'Reference file changed'
        config=importer.default_mapping(source,adapter);options=dict(opts)
        if adapter=='CHARVET':options.update(pressure_unit='MPa',date_format='dmy')
        preview=importer.preview(source,adapter,config,options);byrow={r['source_row']:r for r in preview['rows']}
        codes={f['code'] for f in preview['flags']}
        if adapter=='Arowojobe':
            assert Decimal(byrow[13]['mean_mm'])==Decimal('.49925')
            assert {'PILE_ID_CONFLICT','FIELD_CHART_DATA_MISMATCH','PRESSURE_CALIBRATION_REVIEW','EXTERNAL_LINKS_BLOCKED'}<=codes
            assert byrow[13]['evidence']['mean']['formula'] is not None
            assert not any(r.get('acquired_at') for r in preview['rows'])
        else:
            for row,expected in [(10,'.0475'),(56,'2.6025'),(115,'1.6000')]:
                assert abs(Decimal(byrow[row]['mean_mm'])-Decimal(expected))<Decimal('1e-14') # binary Excel serialization; raw lexemes retained
            assert byrow[103]['original']['time']=='12:00am'
            assert any('TIME_REVERSED' in w for w in byrow[103]['warnings'])
            assert all(r.get('acquired_at') is None for r in preview['rows'])
            assert byrow[18]['source_mean']!=byrow[18]['mean_mm']
            assert byrow[24]['source_differential'] is not None
        assert preview['physical_events']==[]
        print(adapter+': private hash, mapping, provenance, arithmetic and discrepancy assertions PASS; '+str(len(preview['rows']))+' source rows reviewed')

if __name__=='__main__':main()
