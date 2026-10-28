"""Pure decimal measurement kernels; missing is never zero. No acceptance criteria."""
from decimal import Decimal, InvalidOperation, localcontext

METHOD_VERSION="measurements-1"

def decimal(value):
    if value is None or value=="":return None
    if isinstance(value,bool):raise ValueError("Boolean is not a measurement")
    try: result=Decimal(str(value))
    except InvalidOperation:raise ValueError("Enter a finite decimal measurement") from None
    if not result.is_finite():raise ValueError("Enter a finite decimal measurement")
    return result

def convert(value,source,target):
    groups=({"N":Decimal(".001"),"kN":Decimal(1)},
            {"kPa":Decimal(1),"MPa":Decimal(1000),"bar":Decimal(100)},
            {"mm":Decimal(1),"cm":Decimal(10),"m":Decimal(1000)})
    for group in groups:
        if source in group and target in group:
            number=decimal(value)
            with localcontext() as context:
                context.prec=50
                return None if number is None else number*group[source]/group[target]
    raise ValueError("Incompatible or unknown measurement units")

def calibrated(value,unit,calibration):
    """Return the opposite dimension and range warning; coefficient is equipment-specific."""
    coefficient=decimal(calibration["coefficient"]);offset=decimal(calibration["offset"])
    if coefficient is None or coefficient<=0:raise ValueError("Calibration must be invertible with a positive coefficient")
    direct=unit in (("kPa","MPa","bar") if calibration["direction"]=="pressure_to_load" else ("N","kN"))
    with localcontext() as context:
        context.prec=50
        if direct:
            input_value=convert(value,unit,calibration["input_unit"])
            output=None if input_value is None else input_value*coefficient+offset
            output_unit=calibration["output_unit"]
        else:
            normalized=convert(value,unit,calibration["output_unit"])
            input_value=None if normalized is None else (normalized-offset)/coefficient
            output=input_value;output_unit=calibration["input_unit"]
        warning= input_value is not None and not decimal(calibration["range_min"])<=input_value<=decimal(calibration["range_max"])
        return output,output_unit,warning

def movement(raw,baseline,convention,direction="down",unit="mm"):
    if convention not in ("absolute","zero_referenced") or direction not in ("down","up"):
        raise ValueError("Explicit gauge convention and positive direction required")
    value=convert(raw,unit,"mm");base=decimal(baseline)
    if value is None or (convention=="absolute" and base is None):return None
    with localcontext() as context:
        context.prec=50
        return (value-base if convention=="absolute" else value)*(1 if direction=="down" else -1)

def summary(values,allow_reduced=False,policy=""):
    valid=[(index,decimal(value)) for index,value in enumerate(values) if value is not None]
    if not valid or (len(valid)!=len(values) and (not allow_reduced or not policy.strip())):
        return dict(mean=None,spread=None,used=[i for i,_ in valid],denominator=len(valid))
    with localcontext() as context:
        context.prec=50
        numbers=[v for _,v in valid]
        return dict(mean=sum(numbers)/len(numbers),spread=max(numbers)-min(numbers),
                    used=[i for i,_ in valid],denominator=len(numbers))

def change(current,previous):
    a,b=decimal(current),decimal(previous)
    with localcontext() as context:
        context.prec=50
        return None if a is None or b is None else a-b

def rate(current,previous,seconds,same_stage=True,compatible=True):
    delta=change(current,previous);duration=decimal(seconds)
    with localcontext() as context:
        context.prec=50
        return None if delta is None or duration is None or duration<=0 or not same_stage or not compatible else delta*60/duration

def residual_and_recovery(peak,final_zero):
    return dict(residual=decimal(final_zero),recovered=change(peak,final_zero))
