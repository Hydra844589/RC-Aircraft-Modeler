import os
import sys

projectFolder = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(projectFolder, "model"))

from PerformanceModeler import AircraftSettings, analyzeAircraft
from PerformanceReport import writeReport
from XfoilRunner import XfoilError, preparePolars

aircraftName = "examplePlane3" # results go to results/<aircraftName>

# input files
motorCsv = "data/motors/MotorData.csv"
propFile = "data/props/PER3_13x8E.dat" # APC performance file

# airfoils
wingAirfoil = "NACA 2412" # .dat coordinate file, or a name such as "NACA 2412" or "data/airfoils/SD7032.dat"
tailAirfoil = "NACA 0009"
ncrit = 9.0 # air smoothness: 9 = clean wing in calm air, 5 = rough or turbulent
xfoilPath = "" # empty = find XFOIL, or download it on Windows

# weight
weightLb = 10.0 # ready to fly, battery included

# wing
wingSpanFt = 5.0
wingRootChordIn = 12.0
wingTipChordIn = 9.0
wingSweepDeg = 0.0 # at quarter chord
flapDeltaClMax = 0.0 # CLmax added by flaps, 0 = no flaps

# tail
horizontalTailSpanIn = 20.0
horizontalTailChordIn = 7.0 # average chord
verticalTailSpanIn = 9.0 # height
verticalTailChordIn = 7.0 # average chord
tailBoomLengthIn = 0.0 # 0 = no separate boom
tailBoomDiameterIn = 0.0

# fuselage
fuselageAreaFt2 = 0.20 # reference area that the drag coefficient belongs to
fuselageCd = 0.50 # used when there is no drag file
fuselageDragCsv = "" # optional ANSYS or OpenVSP drag file

#lift and drag corrections
clMaxFactor = 0.95 # XFOIL predicts too much lift
dragCrudFactor = 1.5 # multiplies zero-lift drag for gear, gaps and rough finish
turnOswaldE = 0.70 # wing efficiency in turns, 0 = same as level flight

# motor and battery
motorName = "EMAX ECOII 4215 350 Kv" # must match a name in motorCsv
motorKv = 350
motorCount = 1
batteryCells = 8
batteryCapacityMah = 3300.0
batteryUseFraction = 0.80 # the rest is the landing reserve
cellResistanceOhm = 0.006 # per cell
wireResistanceOhm = 0.010 # battery to ESC
motorLeadOhm = 0.0063 # ESC to motor, measured across two leads
motorPoles = 14 # number of magnets
motorInductanceUh = 0.0 # half of an LCR reading across two motor wires, 0 = estimate it
windingTempF = 176.0 # estimate
propTorqueFactor = 1.0 # 1.0 = APC data as published
#Can disable some of these in \model\BldcMotorModeler.py

# speed controller
escDrive = "sixStep" # "sixStep" for most RC ESCs, "sine" for FOC
escTimingDeg = 0.0 # how far the current leads
escSwitchOhm = 0.0015 # estimate
escPwmKhz = 24.0

# flight
altitudeFt = 810 # above sea level
groundFriction = 0.04 # about 0.04 pavement, 0.08 short grass
obstacleHeightFt = 50.0
cruiseHeightFt = 200.0 # climb above the ground before cruise
cruiseSpeedMph = 0.0 # 0 = use the best range speed
minCruiseStallRatio = 1.2 # best range and endurance speeds stay above this x stall speed
speedStepMph = 1.0

# turns
turnSpeedsMph = [] # for example [30, 40, 50], empty = picked for you
turnBankAnglesDeg = [15, 30, 45, 60, 70, 75, 89]
turnStallMarginPct = 10.0 # stay this far below CLmax
maxLoadFactor = 6.0 # g limit of the airframe, 0 = no limit


# nothing below here needs editing
def fullPath(name):
    return os.path.join(projectFolder, name) if name else ""


def checkInputs():
    problems = []
    for label in ("motorCsv", "propFile", "fuselageDragCsv"):
        name = globals()[label]
        if (name or label != "fuselageDragCsv") and not os.path.isfile(fullPath(name)):
            problems.append(f"{label}: file not found: {fullPath(name)}")
    if escDrive not in ("sixStep", "sine"):
        problems.append('escDrive must be "sixStep" or "sine"')
    if not 1 <= ncrit <= 14:
        problems.append("ncrit must be between 1 and 14")
    for label in ("weightLb", "wingSpanFt", "wingRootChordIn", "wingTipChordIn", "motorCount", "batteryCells",
                  "batteryCapacityMah", "speedStepMph"):
        if globals()[label] <= 0:
            problems.append(f"{label} must be above 0")
    if not 0 < batteryUseFraction < 1:
        problems.append("batteryUseFraction must be between 0 and 1")
    if any(not 0 < bank < 90 for bank in turnBankAnglesDeg):
        problems.append("turnBankAnglesDeg must be between 0 and 90")
    if any(speed <= 0 for speed in turnSpeedsMph):
        problems.append("turnSpeedsMph must be above 0")
    if problems:
        sys.exit("Fix these in RunAircraft.py:\n  " + "\n  ".join(problems))


def airfoilPolars(airfoil, mustBeSymmetric=False):
    source = fullPath(airfoil) if airfoil.lower().endswith((".dat", ".txt")) else airfoil
    return preparePolars(source, fullPath("data/airfoils/polars"), projectFolder, fullPath(xfoilPath), ncrit,
                         mustBeSymmetric)


def makeSettings():
    wingPolarFolder, wingAirfoilDat = airfoilPolars(wingAirfoil)
    tailPolarFolder, _ = airfoilPolars(tailAirfoil, mustBeSymmetric=True)
    return AircraftSettings(
        motorCsv=fullPath(motorCsv), propFile=fullPath(propFile), wingPolarFolder=wingPolarFolder,
        wingAirfoilDat=wingAirfoilDat, tailPolarFolder=tailPolarFolder,
        fuselageDragCsv=fullPath(fuselageDragCsv), motorName=motorName, motorKv=motorKv, weightLb=weightLb,
        wingSpanFt=wingSpanFt, wingRootChordIn=wingRootChordIn, wingTipChordIn=wingTipChordIn,
        wingSweepDeg=wingSweepDeg, flapDeltaClMax=flapDeltaClMax,
        horizontalTailSpanIn=horizontalTailSpanIn, horizontalTailChordIn=horizontalTailChordIn,
        verticalTailSpanIn=verticalTailSpanIn, verticalTailChordIn=verticalTailChordIn,
        tailBoomLengthIn=tailBoomLengthIn, tailBoomDiameterIn=tailBoomDiameterIn,
        fuselageAreaFt2=fuselageAreaFt2, fuselageCd=fuselageCd, dragCrudFactor=dragCrudFactor,
        turnOswaldE=turnOswaldE, motorCount=motorCount, batteryCells=batteryCells,
        batteryCapacityMah=batteryCapacityMah, batteryUseFraction=batteryUseFraction,
        cellResistanceOhm=cellResistanceOhm, wireResistanceOhm=wireResistanceOhm, motorLeadOhm=motorLeadOhm,
        motorPoles=motorPoles, motorInductanceUh=motorInductanceUh, escDrive=escDrive, escTimingDeg=escTimingDeg,
        escSwitchOhm=escSwitchOhm, escPwmKhz=escPwmKhz, windingTempC=(windingTempF - 32.0) / 1.8,
        clMaxFactor=clMaxFactor, propTorqueFactor=propTorqueFactor, altitudeFt=altitudeFt,
        groundFriction=groundFriction, obstacleHeightFt=obstacleHeightFt, cruiseHeightFt=cruiseHeightFt,
        cruiseSpeedMph=cruiseSpeedMph, speedStepMph=speedStepMph,
        minCruiseStallRatio=minCruiseStallRatio, turnSpeedsMph=turnSpeedsMph,
        turnBankAnglesDeg=turnBankAnglesDeg, turnStallMarginPct=turnStallMarginPct, maxLoadFactor=maxLoadFactor)


if __name__ == "__main__":
    checkInputs()
    try:
        result = analyzeAircraft(makeSettings())
    except (ValueError, XfoilError) as error:
        sys.exit(f"Could not analyze this aircraft: {error}")
    writeReport(result, os.path.join(projectFolder, "results", aircraftName))
