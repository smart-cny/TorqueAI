from rules_engine import analyze

def test_high_trim():
    f=analyze([{"rpm":700,"short_term_fuel_trim_b1":12,"long_term_fuel_trim_b1":10}])
    assert any(x["code"]=="FUEL_TRIM_B1" for x in f)
