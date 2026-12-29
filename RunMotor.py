import csv
import os
import sys

projectFolder = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(projectFolder, "model"))

from BldcMotorModeler import (PowerSystem, Propeller, compareEffects, findMotor, loadMotors, plotEfficiencyMap,
                              printHeader, printState, solveWithPropeller)
from WingModeler import atmosphere

testName = "T7-4217-13x10E" # results go to results/<testName>

# motor and prop
motorCsv = "data/motors/MotorData.csv"
motorName = "Tornado T7 4217"
motorKv = 520
propFile = "data/props/PER3_13x10E.dat"

# measured motor values, None = use the CSV or an 
noLoadCurrentA = None
noLoadVoltage = None # volts during the no-load test
resistanceOhm = None # between two motor wires, at 77 F
inductanceUh = None # half of an LCR reading between two motor wires
motorPoles = 14 # number of magnets
constantDragShare = 0.5 # part of no-load drag that ignores RPM
saturationDrop = 0.03 # torque constant lost at max current
kvDrive = "sixStep" # ESC type used when Kv was measured
thermalResistance = 0.5 # C per watt with prop airflow
thermalTimeS = 60.0 # warm up time

# battery and wiring
batteryCells = 8
chargePct = 90.0
packVoltage = None  # fixed open circuit volts, overrides cells and charge
motorCount = 1 # motors sharing this battery
cellResistanceOhm = 0.005 # per cell
wireResistanceOhm = 0.010 # battery to ESC
motorLeadOhm = 0.0063 # ESC to motor, measured across two leads

# speed controller
escDrive = "sixStep" # "sixStep" for most RC ESCs, "sine" for FOC
escTimingDeg = 0.0
escSwitchOhm = 0.0015 
escPwmKhz = 24.0
escSwitchTimeNs = 100.0 
escIdleW = 2.0 

# conditions
altitudeFt = 0.0
airTempF = 77.0                      # only used to solve winding temperature
windingTempF = 176.0                 # None = solve for it (slower)
runTimeS = None                      # with windingTempF = None, None = fully warmed up

# Test Parameters
speedsMph = [0, 20, 40, 60, 80] # at full throttle
throttlesPct = [100, 90, 80, 70, 60] # standing still
mapSpeedsMph = [0, 60] # prop lines drawn on the map
mapQuantity = "motorEfficiency" # or "systemEfficiency" to include the ESC
mapContourStep = 5 # percent between lines
showMap = True # False = only save the picture


# nothing below here needs editing
def toC(tempF):
    return None if tempF is None else (tempF - 32.0) / 1.8


def main():
    motor = findMotor(loadMotors(os.path.join(projectFolder, motorCsv)), motorName, motorKv)
    for field, value in (("noLoadCurrentA", noLoadCurrentA), ("noLoadVoltage", noLoadVoltage),
                         ("resistanceOhm", resistanceOhm), ("poles", motorPoles),
                         ("inductanceH", None if inductanceUh is None else inductanceUh * 1e-6),
                         ("constantDragShare", constantDragShare), ("saturationDrop", saturationDrop),
                         ("kvDrive", kvDrive), ("thermalResistance", thermalResistance),
                         ("thermalTimeS", thermalTimeS)):
        if value is not None:
            setattr(motor, field, value)
    system = PowerSystem(
        cells=batteryCells, socFraction=chargePct / 100.0, packVoltage=packVoltage,
        cellResistanceOhm=cellResistanceOhm, dcWireOhm=wireResistanceOhm, motorLeadOhm=motorLeadOhm,
        numMotors=motorCount, driveType=escDrive, currentLeadDeg=escTimingDeg, fetOhm=escSwitchOhm,
        pwmHz=escPwmKhz * 1000.0, switchTimeS=escSwitchTimeNs * 1e-9, escIdleW=escIdleW,
        windingTempC=toC(windingTempF), runTimeS=runTimeS, ambientTempC=toC(airTempF))
    propeller = Propeller(os.path.join(projectFolder, propFile), atmosphere(altitudeFt)[1])
    propLabel = os.path.splitext(os.path.basename(propFile))[0].replace("PER3_", "")
    folder = os.path.join(projectFolder, "results", testName)
    os.makedirs(folder, exist_ok=True)

    print(f"{motor.name} {motor.kv:.0f} Kv, {propLabel}, {system.openCircuitVoltage:.1f} V open circuit, "
          f"{motor.phaseInductance * 1e6:.1f} uH")
    compareEffects(motor, system, propeller)
    results = []
    printHeader("Airspeed, full throttle")
    for speed in speedsMph:
        results.append(solveWithPropeller(motor, system, propeller, speed))
        printState(f"{speed} mph", results[-1])
    printHeader("Throttle, static")
    for throttle in throttlesPct:
        results.append(solveWithPropeller(motor, system, propeller, 0, throttle / 100.0))
        printState(f"{throttle}%", results[-1])

    results = [r for r in results if r]
    if results:
        with open(os.path.join(folder, "motorResults.csv"), "w", newline="") as fileHandle:
            writer = csv.DictWriter(fileHandle, fieldnames=list(results[0]))
            writer.writeheader()
            writer.writerows(results)
    plotEfficiencyMap(motor, system, propeller, propLabel, mapSpeedsMph, mapQuantity, mapContourStep,
                      os.path.join(folder, "efficiencyMap.png"), showMap)


if __name__ == "__main__":
    main()
