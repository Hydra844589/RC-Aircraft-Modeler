# RC Aircraft Modeler

Predicts RC aircraft performance based on defined parameters

**Can Predict:**
- Stall speed, top speed, takeoff distance and climb rate
- Range and endurance at every speed
- Throttle, current draw and battery use
- Turn rate, radius and g load at any speed and bank angle

## Guide

1. Install Python 3.12 or newer.
2. Download this repository and open a terminal in its folder.
3. Install the requirements: `python -m pip install -r requirements.txt`
4. Run it: `python RunAircraft.py`

It runs as downloaded with a made up example plane and takes a few seconds.

| Script | Function |
|---|---|
| `RunAircraft.py` | Predicts the performance of a whole aircraft |
| `RunMotor.py` | Tests one motor, prop, and battery and draws an efficiency map |

## Defining Paramters

Edit only the settings in `RunAircraft.py`. Every setting is at the top, with units.

1. **Aircraft Parameters:** wing span and chords, tail sizes, and total weight.
2. **Motor Selection:** use a name from `data/motors/MotorData.csv`, or add a row for yours.
3. **Select a prop:** point `propFile` at an APC `PER3_*.dat` performance file. Note current version only supports APC prop files.
4. **Battery Metrics:** cells, capacity, and target battery ussage.
5. **Airfoil Selection:** give a `.dat` coordinate file or a 4 digit NACA name such as `"NACA 2412"`. See below.
6. **Fuselage drag:** enter an area and drag coefficient, or point `fuselageDragCsv` at an ANSYS or OpenVSP file.

Note the motor modeler is quite detailed, you can disable some of the parameters to simplify settings in the BLDC Motor Modeler Script
Change `aircraftName` to keep results from different setups.

## Airfoils and XFOIL

The script runs [XFOIL](https://web.mit.edu/drela/Public/web/xfoil/) for you, so there are no polars to make by hand.

- SD7032 and NACA 0009 are already solved, so XFOIL is not needed to try the script.
- On Windows, the first new airfoil downloads XFOIL 6.99 from MIT into the `xfoil` folder and checks the file.
- On Mac or Linux, install XFOIL yourself and set `xfoilPath`. The Ubuntu and Debian package can crash on start. If it does, build XFOIL from the MIT source.
- A new airfoil is solved at 13 Reynolds numbers from 50,000 to 3,000,000. Results are saved in `data/airfoils/polars`, so later runs are instant.
- `ncrit` sets how smooth the air and wing are. Use 9 for a clean wing in calm air, and about 5 for a rough wing or air.

## Results

Saved in `results/<aircraftName>`:

| File | Content |
|---|---|
| `summary.csv` | The numbers printed on screen |
| `levelFlight.csv`, `levelFlight.png` | Drag, throttle, current, range, and endurance at each speed |
| `turnTable.csv` | Every speed and bank angle define |
| `turnLimits.csv`, `turns.png` | The hardest turn possible at each speed |

Each row of the turn table has a status:

| Status | Meaning |
|---|---|
| `sustained` | The motor can hold speed and height through the turn |
| `loses speed` | The turn is possible, but the plane slows down even at full throttle |
| `stall` | The wing cannot make enough lift |
| `over g limit` | More load than `maxLoadFactor` allows |

## How it works

**Motor:** at each throttle, the script finds the current where motor torque equals prop torque:

$$
V_{phase}^2 = (R\,I + k_e\,\omega)^2 + (\omega_{elec}\,L\,I)^2
$$

$$
\tau = \tfrac{3}{2}\,k_e\,I - \tau_{drag}
$$

It also includes battery sag, wiring, winding temperature, magnetic saturation and speed controller losses.

**Level flight:** at each speed, the script finds the throttle where thrust equals drag:

$$
D = q S \left( C_{D0} + k\,C_L^2 \right)
$$

**Endurance and range:** it holds that speed while the battery drains. Current rises as the voltage falls, so the average current is used:

$$
t = \frac{\text{battery used}}{\text{average current}}
\qquad
R = V\,t
$$

**Turns:** for bank angle $\phi$ and speed $V$:

$$
n = \frac{1}{\cos\phi}
$$

$$
\text{turn rate} = \frac{g\sqrt{n^2-1}}{V}
\qquad
\text{radius} = \frac{V^2}{g\sqrt{n^2-1}}
$$

## Limits

- Certain settings have a large effect. `dragCrudFactor` and `fuselageCd` matter most for top speed and range.
- The motor model has not been checked against a thrust stand yet, I plan to do this at some point and will update accodingly. Motor inductance matters most, it is estimated from the data sheet so measure it if you can. Enter half of an LCR meter reading across two motor wires.
- Drag rises at low lift, as in fast flight, and this is included from the XFOIL polars.
- Range is for still air, after takeoff and climb.
- XFOIL tends to predict too much maximum lift. For the SD7032 it is 4-7% above UIUC wind tunnel tests, so `clMaxFactor` lowers it by 5%.
- Trim drag and propwash over the wing are not modeled. The motor runs at the one winding temperature you set.
- The best way to improve accuracy is to measure top speed and current in flight, then adjust `dragCrudFactor` until they match.
- The current version only supports APC prop data files. If you want to use another propeller you'll need to modify an existing APC file or modify the code.


Some of the modelers were compiled from another project and repurposed for this more general performance modeler. Some of the comments and code might not make sense or be relevant within them as a result.

## Sources

- Aerodynamic and performance methods: Gudmundsson, *General Aviation Aircraft Design*
- Airfoil data: XFOIL 6.99 by Mark Drela and Harold Youngren (GPL), run as a separate program
- Wind tunnel comparison: Selig et al., *Summary of Low-Speed Airfoil Data, Vol. 1*, UIUC Low-Speed Airfoil Tests
- Prop data: APC Propellers performance files
- About a dozen other areas I can't remember and don't feel like listing

If you have any comments, questions, or suggestions, feel free to email me at hydra@draconis-systems.com
Thanks for reading :D
