# AutoPerforate for Fusion 360

**AutoPerforate** is a Python script for Autodesk Fusion 360 that automates the creation of perforation patterns on planar faces. It allows for quick generation of sieves, meshes, and speaker grilles with customizable shapes, densities, and safety margins.

## Workflow

| 1. Select Face | 2. Configure | 3. Processing | 4. Result |
| :---: | :---: | :---: | :---: |
| <img src="screenshots/step1.png" width="200"> | <img src="screenshots/step2.png" width="200"> | <img src="screenshots/step3.png" width="200"> | <img src="screenshots/step4.png" width="200"> |
| Select the planar face you want to perforate. | Choose shape, layout (Rect/Circ), size, density, and margin. | The script calculates safe positions and generates the sketch. | The pattern is extruded (cut) through the body automatically. |

## Features

* **Pattern Shapes:** Circle, Hexagon, Triangle.
* **Layout Modes:**
    * *Rectangular:* Standard grid layout.
    * *Circular:* Concentric pattern radiating from the center.
* **Smart Margin:** Define a minimum distance from edges to prevent broken geometry or open loops.
* **Density Control:** Input desired open area percentage (e.g., 20%), and the script calculates the pitch automatically.

## Installation

1.  Download this repository.
2.  Open Fusion 360.
3.  Press `Shift + S` to open the **Scripts and Add-Ins** dialog.
4.  Click on the **Scripts** tab and then **Create** (to find your folder path) or simply copy the script folder into:
    * **Windows:** `%appdata%\Autodesk\Autodesk Fusion 360\API\Scripts\`
    * **Mac:** `~/Library/Application Support/Autodesk/Autodesk Fusion 360/API/Scripts/`
5.  Restart Fusion 360 or refresh the list.

## Usage

1.  Run the script **AutoPerforate** from "My Scripts".
2.  Select a **Planar Face**.
3.  Adjust settings:
    * **Shape:** Geometry of the hole.
    * **Hole Size:** Diameter or width of the shape.
    * **Density:** Percentage of surface area to be removed (approximate).
    * **Min. Edge Margin:** Minimum solid material to leave around the outer edges.
4.  Click **OK**.

## Requirements

* Autodesk Fusion 360