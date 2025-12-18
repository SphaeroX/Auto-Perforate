import adsk.core
import adsk.fusion
import adsk.cam
import traceback
import math

# Global list to keep handlers referenced
_handlers = []

# --- 1. Define Execute Handler (Logic when OK is clicked) ---


class PatternCommandExecuteHandler(adsk.core.CommandEventHandler):
    def notify(self, args):
        try:
            app = adsk.core.Application.get()
            design = app.activeProduct
            ui = app.userInterface

            # Get inputs
            inputs = args.command.commandInputs
            faceSelection = inputs.itemById('faceSelect').selection(0)
            selectedFace = adsk.fusion.BRepFace.cast(faceSelection.entity)

            patternStyle = inputs.itemById('patternStyle').selectedItem.name
            shapeType = inputs.itemById('shapeType').selectedItem.name
            holeSize = inputs.itemById('holeSize').value  # internal units (cm)
            densityPercent = inputs.itemById('density').value
            edgeMargin = inputs.itemById(
                'edgeMargin').value  # internal units (cm)

            # Validate input
            if densityPercent <= 0:
                densityPercent = 1
            if densityPercent > 80:
                densityPercent = 80
            fraction = densityPercent / 100.0

            # Calculate logic
            radius = holeSize / 2.0
            area_hole = 0

            if shapeType == 'Circle':
                area_hole = math.pi * (radius ** 2)
            elif shapeType == 'Hexagon':
                area_hole = 2.598 * (radius ** 2)
            elif shapeType == 'Triangle':
                area_hole = 1.299 * (radius ** 2)

            # Pitch = distance between centers
            pitch = math.sqrt(area_hole / fraction)

            # --- Geometry Creation ---
            rootComp = design.rootComponent
            if selectedFace.body.parentComponent:
                rootComp = selectedFace.body.parentComponent

            # Create Sketch
            sketch = rootComp.sketches.add(selectedFace)
            sketch.name = "Perforation_Sketch"
            sketch.isComputeDeferred = True

            # Analyze Face Bounds
            minPoint = selectedFace.boundingBox.minPoint
            maxPoint = selectedFace.boundingBox.maxPoint

            pMin = sketch.modelToSketchSpace(minPoint)
            pMax = sketch.modelToSketchSpace(maxPoint)

            min_x = min(pMin.x, pMax.x)
            max_x = max(pMin.x, pMax.x)
            min_y = min(pMin.y, pMax.y)
            max_y = max(pMin.y, pMax.y)

            center_x = (min_x + max_x) / 2.0
            center_y = (min_y + max_y) / 2.0

            # Prepare Edge List
            face_edges = []
            for loop in selectedFace.loops:
                for coedge in loop.coEdges:
                    face_edges.append(coedge.edge)

            measureMgr = app.measureManager
            points_to_draw = []

            # --- POINT GENERATION ---
            if patternStyle == 'Rectangular':
                start_x = min_x - pitch
                end_x = max_x + pitch
                start_y = min_y - pitch
                end_y = max_y + pitch

                curr_x = start_x
                while curr_x <= end_x:
                    curr_y = start_y
                    while curr_y <= end_y:
                        points_to_draw.append(
                            adsk.core.Point3D.create(curr_x, curr_y, 0))
                        curr_y += pitch
                    curr_x += pitch

            elif patternStyle == 'Circular':
                dx = max(abs(max_x - center_x), abs(min_x - center_x))
                dy = max(abs(max_y - center_y), abs(min_y - center_y))
                max_radius = math.sqrt(dx*dx + dy*dy) + pitch

                current_r = 0.0
                while current_r <= max_radius:
                    if current_r < 0.0001:
                        points_to_draw.append(
                            adsk.core.Point3D.create(center_x, center_y, 0))
                    else:
                        circumference = 2 * math.pi * current_r
                        num_points = int(circumference / pitch)
                        if num_points > 0:
                            angle_step = (2 * math.pi) / num_points
                            for i in range(num_points):
                                angle = i * angle_step
                                px = center_x + current_r * math.cos(angle)
                                py = center_y + current_r * math.sin(angle)
                                points_to_draw.append(
                                    adsk.core.Point3D.create(px, py, 0))
                    current_r += pitch

            # --- VALIDATION LOOP ---
            final_points = []
            evaluator = selectedFace.evaluator
            min_allowed_dist = radius + edgeMargin

            for skPoint in points_to_draw:
                worldPoint = sketch.sketchToModelSpace(skPoint)

                valid_center = False
                try:
                    ret, param = evaluator.getParameterAtPoint(worldPoint)
                    if ret and evaluator.isParameterOnFace(param):
                        valid_center = True
                except:
                    pass

                if valid_center:
                    is_safe = True
                    for edge in face_edges:
                        dist = measureMgr.measureMinimumDistance(
                            worldPoint, edge).value
                        if dist < min_allowed_dist:
                            is_safe = False
                            break
                    if is_safe:
                        final_points.append(skPoint)

            if len(final_points) == 0:
                ui.messageBox(
                    "No holes fit on the selected face (check margins).")
                sketch.deleteMe()
                return

            if len(final_points) > 3000:
                ui.messageBox(
                    f"Warning: Generating {len(final_points)} holes.")

            # --- DRAWING ---
            sketchCircles = sketch.sketchCurves.sketchCircles
            sketchLines = sketch.sketchCurves.sketchLines

            for pt in final_points:
                if shapeType == 'Circle':
                    sketchCircles.addByCenterRadius(pt, radius)
                elif shapeType == 'Hexagon':
                    create_polygon(sketchLines, pt, radius, 6)
                elif shapeType == 'Triangle':
                    create_polygon(sketchLines, pt, radius, 3)

            sketch.isComputeDeferred = False

            # --- EXTRUDE ---
            if sketch.profiles.count > 0:
                profColl = adsk.core.ObjectCollection.create()
                target_area = area_hole
                tolerance = target_area * 0.6

                for prof in sketch.profiles:
                    try:
                        a = prof.areaProperties(
                            adsk.fusion.CalculationAccuracy.LowCalculationAccuracy).area
                        if a < (target_area + tolerance):
                            profColl.add(prof)
                    except:
                        pass

                if profColl.count > 0:
                    extrudes = rootComp.features.extrudeFeatures
                    extInput = extrudes.createInput(
                        profColl, adsk.fusion.FeatureOperations.CutFeatureOperation)
                    extInput.setAllExtent(
                        adsk.fusion.ExtentDirections.NegativeExtentDirection)
                    extrudes.add(extInput)
                else:
                    ui.messageBox("No suitable profiles found.")

        except:
            if adsk.core.Application.get().userInterface:
                adsk.core.Application.get().userInterface.messageBox(
                    'Failed:\n{}'.format(traceback.format_exc()))

# --- 2. Define Destroy Handler (Cleans up script when UI closes) ---


class PatternCommandDestroyHandler(adsk.core.CommandEventHandler):
    def notify(self, args):
        try:
            # When command UI is closed (OK or Cancel), terminate the script
            adsk.terminate()
        except:
            pass

# --- 3. Define Created Handler (Builds UI) ---


class PatternCommandCreatedHandler(adsk.core.CommandCreatedEventHandler):
    def notify(self, args):
        try:
            cmd = args.command
            inputs = cmd.commandInputs

            # Selection
            selInput = inputs.addSelectionInput(
                'faceSelect', 'Select Face', 'Select a planar face.')
            selInput.addSelectionFilter('PlanarFaces')
            selInput.setSelectionLimits(1, 1)

            # Pattern Style
            styleInput = inputs.addDropDownCommandInput(
                'patternStyle', 'Pattern Layout', adsk.core.DropDownStyles.TextListDropDownStyle)
            styleInput.listItems.add('Rectangular', True)
            styleInput.listItems.add('Circular', False)

            # Shape Type
            dropInput = inputs.addDropDownCommandInput(
                'shapeType', 'Hole Shape', adsk.core.DropDownStyles.TextListDropDownStyle)
            dropInput.listItems.add('Circle', True)
            dropInput.listItems.add('Hexagon', False)
            dropInput.listItems.add('Triangle', False)

            # Size
            inputs.addValueInput('holeSize', 'Hole Size (Dia/Width)',
                                 'mm', adsk.core.ValueInput.createByReal(0.5))

            # Density
            inputs.addValueInput('density', 'Density (%)',
                                 '', adsk.core.ValueInput.createByReal(20.0))

            # Edge Margin
            inputs.addValueInput(
                'edgeMargin', 'Min. Edge Margin', 'mm', adsk.core.ValueInput.createByReal(0.2))

            # Connect Execute Handler
            onExecute = PatternCommandExecuteHandler()
            cmd.execute.add(onExecute)
            _handlers.append(onExecute)

            # Connect Destroy Handler (New)
            onDestroy = PatternCommandDestroyHandler()
            cmd.destroy.add(onDestroy)
            _handlers.append(onDestroy)

        except:
            if adsk.core.Application.get().userInterface:
                adsk.core.Application.get().userInterface.messageBox(
                    'Failed:\n{}'.format(traceback.format_exc()))

# --- Helper Function ---


def create_polygon(sketchLines, center, radius, sides):
    angle_step = (2 * math.pi) / sides
    points = []
    start_angle = -math.pi / 2

    for i in range(sides):
        theta = start_angle + (i * angle_step)
        x = center.x + radius * math.cos(theta)
        y = center.y + radius * math.sin(theta)
        points.append(adsk.core.Point3D.create(x, y, 0))

    for i in range(sides):
        p1 = points[i]
        p2 = points[(i+1) % sides]
        sketchLines.addByTwoPoints(p1, p2)

# --- Main Run/Stop ---


def run(context):
    try:
        app = adsk.core.Application.get()
        ui = app.userInterface

        # Clean up old definitions if they stuck around
        cmdDef = ui.commandDefinitions.itemById('PatternGenCmd_v9')
        if cmdDef:
            cmdDef.deleteMe()

        cmdDef = ui.commandDefinitions.addButtonDefinition(
            'PatternGenCmd_v9', 'Create Perforation', 'Creates holes.', '')

        onCommandCreated = PatternCommandCreatedHandler()
        cmdDef.commandCreated.add(onCommandCreated)
        _handlers.append(onCommandCreated)

        cmdDef.execute()
        adsk.autoTerminate(False)

    except:
        if adsk.core.Application.get().userInterface:
            adsk.core.Application.get().userInterface.messageBox(
                'Failed:\n{}'.format(traceback.format_exc()))


def stop(context):
    try:
        app = adsk.core.Application.get()
        ui = app.userInterface
        cmdDef = ui.commandDefinitions.itemById('PatternGenCmd_v9')
        if cmdDef:
            cmdDef.deleteMe()
    except:
        pass
