"""Explicit synthetic setup fixture, never used as a real project default."""
def capture_clock():
    from datetime import datetime,timezone
    from pylemetrics.domain.timing import FakeClock
    return FakeClock(datetime(2026,1,1,23,59,50,tzinfo=timezone.utc))

def populate(service):
    author="Synthetic verification operator"
    pile=service.save("pile",{"name":"SYNTHETIC P01","diameter_mm":"450","length_m":"12","pile_type":"Synthetic bored pile"},author)
    equipment=service.save("equipment",{"name":"SYNTHETIC JACK","equipment_type":"Hydraulic jack","serial":"DEMO-001","capacity_kn":"500","inspection":"Synthetic reference only"},author)
    test=service.save("test",{"name":"SYNTHETIC T01","pile_id":pile["id"],"swl_kn":"200","planned_max_kn":"300","actual_load_kn":None,"interpreted_failure_kn":None,"procedure":"Not adopted - synthetic setup"},author)
    service.save("calibration",{"name":"SYNTHETIC CAL-01","equipment_id":equipment["id"],"direction":"pressure_to_load","pressure_unit":"bar","input_unit":"bar","output_unit":"kN","coefficient":"2.5","offset":"0","range_min":"0","range_max":"150","date":"Synthetic only; not valid for field use"},author)
    service.save("gauges",{"name":"SYNTHETIC FOUR GAUGES","test_id":test["id"],"convention":"absolute","positive_direction":"down","channels":[{"name":f"SYN-G{i+1}","resolution_mm":"0.001","baseline_mm":None} for i in range(4)]},author)
    return pile
