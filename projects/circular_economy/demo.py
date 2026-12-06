import json
from .economics import information_value

def run():
    return {'evidence_type':'SIMULATED','unit':'SAR/tonne','result':information_value([.4,.6],[[500,-100],[200,100]],[[.9,.1],[.1,.9]],35)}
if __name__=='__main__': print(json.dumps(run(),indent=2))
