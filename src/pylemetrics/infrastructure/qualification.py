"""Synthetic full-duration release exercises; never a field-test default."""
from copy import deepcopy
from datetime import datetime, timezone
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path

from pylemetrics.application.synthetic import populate, criterion_definition
from pylemetrics.application.protocols import profile
from pylemetrics.application.live import LiveService
from pylemetrics.domain.protocol import offsets, resolve
from pylemetrics.domain.timing import FakeClock


def qualify(service, folder):
    """Exercise actual use cases/storage/renderers with simulated attended events."""
    folder = Path(folder)
    if folder.exists():
        raise ValueError('Qualification requires a NEW synthetic evidence directory')
    folder.mkdir(parents=True)
    results = []
    author = 'SYNTHETIC qualification operator'
    names = ('Arowojobe', 'CHARVET', 'CHARVET five-minute unloading user variant')
    for number, name in enumerate(names):
        case = folder / str(number + 1)
        case.mkdir()
        project = case / 'Synthetic.pmetrics'
        service.new(project, dict(name='SYNTHETIC ' + name, timezone='Africa/Lagos'), author)
        populate(service)
        gauges = service.records('gauges')[0]
        data = deepcopy(gauges['data'])
        for channel in data['channels']:
            channel['baseline_mm'] = '0'
        service.save('gauges', data, author, gauges['id'], gauges['version'], 'Synthetic zero setup')
        plan = profile(name, 200)
        plan.update(test_id=service.records('test')[0]['id'], status='reviewed_plan',
                    maximum_hold_confirmed=True, inter_cycle_rest_minutes=7,
                    confirmed_maximum_minutes=max(s['hold_minutes'] for s in plan['stages']),
                    confirmed_peak_holds=[{k: s[k] for k in ('cycle', 'target_kn', 'hold_minutes')}
                                          for s in plan['stages'] if s['branch'] == 'peak'],
                    confirmation_note='SYNTHETIC explicit custom maximum confirmation; not standards adoption')
        schedule = resolve(plan)
        protocol = service.save('protocol', plan, author)
        clock = FakeClock(datetime(2026, 1, 1, 23, 51, tzinfo=timezone.utc))
        live = LiveService(service, clock)
        service.live = live
        identity = live.start(protocol['id'], gauges['id'], service.records('calibration')[0]['id'], author)
        total = 0
        for index, stage in enumerate(plan['stages'], 1):
            live.action('target_reached', 'SYNTHETIC observed target; no pump command')
            anchor = clock.stamp()
            slots = offsets(stage, anchor.utc)
            for slot, seconds in enumerate(slots):
                clock.advance(seconds - (clock.stamp().monotonic - anchor.monotonic))
                # Deliberately synthetic, precise four-channel arithmetic; not a soil model.
                value = Decimal(index) / 100 + Decimal(slot) / 10000
                live.capture(dict(raw=[str(value + Decimal(c) / 100000) for c in range(4)],
                                  pressure=str(Decimal(str(stage['target_kn'])) / Decimal('2.5')),
                                  pressure_unit='bar', actual_load=None, load_unit='kN',
                                  acquired_at=clock.stamp().utc.isoformat(), stage=index, slot=slot,
                                  notes='SYNTHETIC generated observation; full planned elapsed time'),
                             f'qualification-{number}-{index}-{slot}')
                total += 1
            clock.advance(float(stage['hold_minutes']) * 60 - slots[-1])
            if index == len(plan['stages']):
                live.action('complete', 'SYNTHETIC completed planned sequence')
            elif stage['branch'] == 'peak':
                live.action('peak_observation_complete', 'SYNTHETIC peak endpoint')
                clock.advance(180 if number == 0 else 181)
                live.action('unloading_begun', 'SYNTHETIC separate physical unloading')
            elif plan['stages'][index]['cycle'] != stage['cycle']:
                live.action('inter_cycle_rest', 'SYNTHETIC separate rest')
                clock.advance(plan['inter_cycle_rest_minutes'] * 60)
                live.action('begin_cycle', 'SYNTHETIC next cycle')
            else:
                live.action('load_change_begun', 'SYNTHETIC physical change')
            clock.advance(10)
        assert live.engine.state.state == 'complete'
        assert total == len(schedule)
        rows = live.readings()
        assert Decimal(rows[0]['mean_mm']) == Decimal('.010015')
        assert all(Decimal(r['actual_load_kn']) == Decimal(str(plan['stages'][r['stage']-1]['target_kn'])) for r in rows)
        old = service.record(identity)
        correction = deepcopy(rows[-1])
        live.capture(dict(raw=correction['raw'], actual_load=correction['actual_load_kn'], load_unit='kN',
                          acquired_at=correction['acquired_at'], stage=correction['stage'], slot=correction['slot'],
                          supersedes=correction['id'], notes='SYNTHETIC authorized explanatory amendment'),
                     f'qualification-{number}-amendment')
        assert len(service.record(identity, old['version'])['data']['events']) == len(old['data']['events'])
        analysis = service.analysis.save(identity, dict(direct=True, raw_overlay=True, target_fallback=False,
                                         include_incomplete=False), 'SYNTHETIC full profile analysis', author)
        criterion = service.assessments.save_criterion(analysis['id'], criterion_definition(fraction='.1'), author)
        assessment = service.assessments.save(analysis['id'], [criterion['id']], 'SYNTHETIC profile assessment', author)
        result = service.assessments.get('assessment', assessment['id'])['data']
        assert result['dimensions']['configured_performance'] == 'not_evaluated'
        assert result['ultimate_failure_load_kn'] is None
        for status in ('checked', 'issued'):
            review = service.assessments.review(assessment['id'], 1, status, author, 'Synthetic reviewer',
                                                'SYNTHETIC local review only; no engineering approval', True)
        activity = service.latest_activity(review['id'], 1)
        reports = []
        for template in ('field', 'complete'):
            report = service.generate_report(activity, True, template)
            for format in ('pdf', 'xlsx'):
                service.save_report_as(report, case / f'{template}.{format}', format)
            reports.append(report)
        # Regeneration is a new revision, never replacement of issued bytes.
        original = Path(service.report_path(reports[-1])).read_bytes()
        service.generate_report(activity, True, 'complete')
        assert Path(service.report_path(reports[-1])).read_bytes() == original
        evidence = case / 'SYNTHETIC-evidence.txt'
        evidence.write_text('SYNTHETIC qualification evidence only', encoding='utf-8')
        service.attach(evidence, author)
        count = len(service.record(identity)['data']['events'])
        service.backup(case / 'backup.zip')
        service.close()
        service.open(project)
        assert len(service.record(identity)['data']['events']) == count
        service.close()
        restored = case / 'Restored.pmetrics'
        service.restore(case / 'backup.zip', restored)
        service.open(restored)
        assert len(service.record(identity)['data']['events']) == count
        assert Path(service.report_path(reports[-1])).read_bytes() == original
        assert service.attachments()
        service.close()
        results.append(dict(profile=name, stages=len(plan['stages']), observations=total,
                            simulated_seconds=clock.stamp().monotonic, physical_attendance=False,
                            events=count, reports=3, backup_restore='passed',
                            full_report_sha256=sha256(original).hexdigest(),
                            configured_performance=result['dimensions']['configured_performance'],
                            deviations=result['deviations']))
    (folder / 'result.json').write_text(json.dumps(results, indent=2), encoding='utf-8')
    return results
