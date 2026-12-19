"""Draw the pictures of the DIN rail mount: the mount alone, the assembly on a rail and the parts sheet.

    python Tools/make_mount_pictures.py --clip path/to/din_clip_heat_insert.stl

Needs CadQuery 2.x (which brings VTK), numpy, pillow and matplotlib, and KiCad 10 for the 3D model of the board
(kicad-cli is called to export it; --kicad-cli names another one, --board-glb a model exported earlier).
The board is shown with a black solder mask: it is exported from a temporary copy of the board file that has a
black stackup added (board_for_pictures.py), because the board file itself sets no colours.
The DIN rail clip is not part of this repository: download din_clip_heat_insert.stl from
https://www.printables.com/model/537942 and pass it with --clip. Without it a plain block stands in.

The pictures are orthographic renders of the CAD models with outlines drawn where the depth of the picture
jumps or bends. Writes Images/TinyFan2350_DIN_Mount.png, _DIN_Mount_Assembly.png and _DIN_Mount_BOM.png.
"""
import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

import cadquery as cq
import numpy as np
import vtk
from PIL import Image
from vtk.util import numpy_support

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
sys.path.insert(0, str(PROJECT / "Mount"))
import TinyFan2350_DIN_Mount as design
import board_for_pictures
import tinyfan_art as art

IMAGES = PROJECT / "Images"
BOARD = PROJECT / "KiCad" / "Tiny Fan RP2350.kicad_pcb"
SUPERSAMPLE = 2

PRINTED = (0.91, 0.90, 0.86)
CLIP_COLOUR = (0.20, 0.20, 0.21)
STEEL = (0.52, 0.53, 0.55)
BRASS = (0.83, 0.66, 0.24)
NYLON = (0.96, 0.96, 0.93)
RAIL = (0.80, 0.82, 0.84)
BOARD_BODY = (0.055, 0.055, 0.06)     # the board's own material, seen at its edges: drawn as dark as the mask

PCB_THICKNESS = 1.6
WASHER_THICKNESS = 0.8
RAIL_FRONT_Z = -4.6             # the clip's rail seat, measured from the mount's underside
RAIL_CENTRE_Y = design.BOARD_WIDTH / 2


# ---------------------------------------------------------------------------------------------
# Models
# ---------------------------------------------------------------------------------------------
def polydata_of(shape, tolerance=0.03, angular=0.12):
    """A CadQuery shape as triangles."""
    solid = shape.val() if isinstance(shape, cq.Workplane) else shape
    vertices, triangles = solid.tessellate(tolerance, angular)
    points = vtk.vtkPoints()
    for vertex in vertices:
        points.InsertNextPoint(vertex.x, vertex.y, vertex.z)
    cells = vtk.vtkCellArray()
    for a, b, c in triangles:
        cells.InsertNextCell(3, (a, b, c))
    data = vtk.vtkPolyData()
    data.SetPoints(points)
    data.SetPolys(cells)
    return data


def moved(data, matrix=None, offset=(0.0, 0.0, 0.0)):
    transform = vtk.vtkTransform()
    transform.PostMultiply()
    if matrix is not None:
        transform.SetMatrix([value for row in matrix for value in row])
    transform.Translate(*offset)
    step = vtk.vtkTransformPolyDataFilter()
    step.SetTransform(transform)
    step.SetInputData(data)
    step.Update()
    return step.GetOutput()


def board_model(glb_path):
    """The board with its parts from KiCad's GLB export, in the mount's frame with its underside at Z = 0."""
    importer = vtk.vtkGLTFImporter()
    importer.SetFileName(str(glb_path))
    window = vtk.vtkRenderWindow()
    window.SetOffScreenRendering(1)
    renderer = vtk.vtkRenderer()
    window.AddRenderer(renderer)
    importer.SetRenderWindow(window)
    importer.Update()
    pieces = []
    body_colours = set()
    actors = renderer.GetActors()
    actors.InitTraversal()
    while True:
        actor = actors.GetNextActor()
        if actor is None:
            break
        source = actor.GetMapper().GetInput()
        if source is None or source.GetNumberOfCells() == 0:
            continue
        placed = vtk.vtkTransformPolyDataFilter()
        transform = vtk.vtkTransform()
        transform.SetMatrix(actor.GetMatrix())
        placed.SetTransform(transform)
        placed.SetInputData(source)
        placed.Update()
        piece = vtk.vtkPolyData()
        piece.ShallowCopy(placed.GetOutput())
        piece.GetPointData().Initialize()
        colour = tuple(int(round(255 * value)) for value in actor.GetProperty().GetColor())
        pieces.append((piece, colour))
        # KiCad exports the board's own material face by face. Its two large faces are the only opaque pieces
        # that cover the whole outline (the solder mask over them is translucent): they give away its colour.
        x_low, x_high, _, _, z_low, z_high = piece.GetBounds()                   # glTF: metres, Y up
        covers_the_board = (
            x_high - x_low > 0.9e-3 * design.BOARD_LENGTH and z_high - z_low > 0.9e-3 * design.BOARD_WIDTH
        )
        if covers_the_board and actor.GetProperty().GetOpacity() > 0.99:
            body_colours.add(colour)
    merged = vtk.vtkAppendPolyData()
    board_body = tuple(int(round(255 * value)) for value in BOARD_BODY)
    for piece, colour in pieces:
        if colour in body_colours:
            colour = board_body
        colours = numpy_support.numpy_to_vtk(np.tile(np.array(colour, dtype=np.uint8), (piece.GetNumberOfCells(), 1)), deep=True)
        colours.SetName("colour")
        piece.GetCellData().SetScalars(colours)
        merged.AddInputData(piece)
    merged.Update()
    # glTF: metres, Y up, KiCad's Y along -Z  ->  millimetres, Z up, Y from the board's lower edge
    return moved(merged.GetOutput(), matrix=[[1000, 0, 0, 0], [0, 0, -1000, 0], [0, 1000, 0, 0], [0, 0, 0, 1]])


def export_board(kicad_cli, folder):
    """KiCad's own 3D model of the board, exported from a temporary copy with a black solder mask.

    The SOIC-8 model of U2 is in a plugin library that only the designer has, so KiCad's own SOIC-8 stands in
    for it, as in make_production_files.py."""
    models = Path(folder) / "models"
    stand_in = models / "3dmodels" / "org_fabcloud_gitlab_electronics_kicad" / "fab.3dshapes" / "SOIC-8_3.9x4.9mm_P1.27mm.step"
    stand_in.parent.mkdir(parents=True)
    library = Path(kicad_cli).resolve().parent.parent / "share" / "kicad" / "3dmodels" / "Package_SO.3dshapes" / stand_in.name
    stand_in.write_bytes(library.read_bytes())
    output = Path(folder) / "board.glb"
    black = board_for_pictures.picture_copy(BOARD)
    try:
        subprocess.run(
            [str(kicad_cli), "pcb", "export", "glb", "--force", "--subst-models", "--include-silkscreen", "--include-pads",
             "--include-soldermask", "--user-origin", "317.3x292.5mm", "-D", "KICAD9_3RD_PARTY=%s" % models,
             "--output", str(output), str(black)],
            check=True, capture_output=True,
        )
    finally:
        board_for_pictures.remove_copy(black)
    return output


def clip_model(stl_path):
    """The DIN clip under the mount: flat face against the underside, fixed hook towards the USB-C edge."""
    if stl_path:
        reader = vtk.vtkSTLReader()
        reader.SetFileName(str(stl_path))
        reader.Update()
        data = reader.GetOutput()
    else:
        data = polydata_of(cq.Workplane("XY").box(design.CLIP_LENGTH, design.CLIP_WIDTH, 7.5, centered=(False, True, False)))
    # clip frame: X from the hook end, Y across, Z from the flat face towards the rail
    return moved(data, matrix=[[0, -1, 0, design.CLIP_CENTRE_X], [-1, 0, 0, design.CLIP_HOOK_END_Y], [0, 0, -1, 0], [0, 0, 0, 1]])


def rail_model(length=150.0):
    """35 x 7.5 mm top-hat rail, 1 mm thick, along X."""
    front, back = RAIL_FRONT_Z, RAIL_FRONT_Z - 7.5
    profile = [
        (-17.5, front), (-13.5, front), (-13.5, back + 1), (13.5, back + 1), (13.5, front), (17.5, front),
        (17.5, front - 1), (14.5, front - 1), (14.5, back), (-14.5, back), (-14.5, front - 1), (-17.5, front - 1),
    ]
    rail = cq.Workplane("YZ").polyline(profile).close().extrude(length).translate((design.CLIP_CENTRE_X - length / 2, RAIL_CENTRE_Y, 0))
    return polydata_of(rail)


def screw_model(length, head_diameter=5.5, head_height=3.0):
    """Socket head screw, the underside of its head at Z = 0, pointing down."""
    head = cq.Workplane("XY").circle(head_diameter / 2).extrude(head_height).faces(">Z").workplane().polygon(6, 2.9).cutBlind(-1.8)
    shank = cq.Workplane("XY").circle(1.5).extrude(-length)
    return polydata_of(head.union(shank))


def ring_model(outer, inner, height):
    return polydata_of(cq.Workplane("XY").circle(outer / 2).circle(inner / 2).extrude(height))


class Scene:
    def __init__(self):
        self.items = []

    def add(self, data, colour=None, offset=(0.0, 0.0, 0.0)):
        """colour = None keeps the model's own colours (the board)."""
        self.items.append((moved(data, offset=offset) if any(offset) else data, colour))
        return self


# how far each kind of part is pulled out of the assembly in the exploded view, mm along Z
EXPLODED = {
    "board_screws": 50.0, "washers": 41.0, "board": 26.0, "mount_inserts": 8.0, "clip_screws": 12.0,
    "clip_inserts": -8.0, "clip": -19.0,
}


def build_scene(models, exploded=False, rail=True, board=True):
    """The assembly; exploded pulls the parts apart along Z."""
    lift = dict(EXPLODED) if exploded else {}
    scene = Scene()
    scene.add(models["mount"], PRINTED)
    board_z = design.STANDOFF_TOP_Z
    if board:
        scene.add(models["board"], None, (0, 0, board_z + lift.get("board", 0)))
        for x, y in design.BOARD_HOLES:
            scene.add(models["washer"], NYLON, (x, y, board_z + PCB_THICKNESS + lift.get("washers", 0)))
            scene.add(models["board_screw"], STEEL, (x, y, board_z + PCB_THICKNESS + WASHER_THICKNESS + lift.get("board_screws", 0)))
    for x, y in design.BOARD_HOLES:
        scene.add(models["insert"], BRASS, (x, y, design.INSERT_SEAT_Z - 4.0 + lift.get("mount_inserts", 0)))
    for x, y in design.CLIP_SCREWS:
        scene.add(models["clip_screw"], STEEL, (x, y, design.SPINE_TOP_Z - design.CLIP_SCREW_HEAD_DEPTH + lift.get("clip_screws", 0)))
        scene.add(models["insert"], BRASS, (x, y, -4.0 + lift.get("clip_inserts", 0)))
    scene.add(models["clip"], CLIP_COLOUR, (0, 0, lift.get("clip", 0)))
    if rail and not exploded:
        scene.add(models["rail_short" if rail == "short" else "rail"], RAIL)
    return scene


# ---------------------------------------------------------------------------------------------
# Rendering
# ---------------------------------------------------------------------------------------------
def render(scene, width, height, direction, scale, focus, up=(0, 0, 1)):
    """Orthographic picture of the scene, seen from `direction` (a vector from the scene to the eye).

    scale = half the picture's height in millimetres; focus = the point in its middle.
    Returns the picture and a function that gives the pixel position of a point in space."""
    renderer = vtk.vtkRenderer()
    renderer.SetBackground(1, 1, 1)
    for data, colour in scene.items:
        normals = vtk.vtkPolyDataNormals()
        normals.SetInputData(data)
        normals.SetFeatureAngle(35)
        normals.SplittingOn()
        mapper = vtk.vtkPolyDataMapper()
        mapper.SetInputConnection(normals.GetOutputPort())
        actor = vtk.vtkActor()
        actor.SetMapper(mapper)
        if colour is None:
            mapper.SetScalarModeToUseCellData()
        else:
            mapper.ScalarVisibilityOff()
            actor.GetProperty().SetColor(*colour)
        actor.GetProperty().SetAmbient(0.42)
        actor.GetProperty().SetDiffuse(0.62)
        actor.GetProperty().SetSpecular(0.0)
        renderer.AddActor(actor)
    window = vtk.vtkRenderWindow()
    window.SetOffScreenRendering(1)
    window.SetMultiSamples(0)
    window.AddRenderer(renderer)
    window.SetSize(width * SUPERSAMPLE, height * SUPERSAMPLE)
    camera = renderer.GetActiveCamera()
    camera.ParallelProjectionOn()
    eye = np.array(direction, dtype=float)
    eye /= np.linalg.norm(eye)
    camera.SetFocalPoint(*focus)
    camera.SetPosition(*(np.array(focus) + 600.0 * eye))
    camera.SetViewUp(*up)
    camera.SetParallelScale(scale)
    renderer.ResetCameraClippingRange()
    renderer.RemoveAllLights()
    for position, strength in (((0.35, -0.55, 1.0), 0.85), ((-1.0, -0.3, 0.6), 0.35), ((0.6, 1.0, 0.4), 0.25)):
        light = vtk.vtkLight()
        light.SetLightTypeToSceneLight()
        light.SetPosition(*(np.array(focus) + 1000.0 * np.array(position)))
        light.SetFocalPoint(*focus)
        light.SetIntensity(strength)
        renderer.AddLight(light)
    window.Render()

    grab = vtk.vtkWindowToImageFilter()
    grab.SetInput(window)
    grab.ReadFrontBufferOff()
    grab.Update()
    picture = grab.GetOutput()
    columns, rows, _ = picture.GetDimensions()
    colours = numpy_support.vtk_to_numpy(picture.GetPointData().GetScalars()).reshape(rows, columns, -1)[::-1, :, :3].astype(np.float32)
    depth_buffer = vtk.vtkFloatArray()
    window.GetZbufferData(0, 0, columns - 1, rows - 1, depth_buffer)
    depth = numpy_support.vtk_to_numpy(depth_buffer).reshape(rows, columns)[::-1]
    near, far = camera.GetClippingRange()
    distance = near + depth.astype(np.float64) * (far - near)          # millimetres from the eye plane

    # outlines: where the depth jumps (an edge in front of something) or bends (a crease)
    empty = depth >= 0.999999
    distance[empty] = far
    padded = np.pad(distance, 1, mode="edge")
    centre = padded[1:-1, 1:-1]
    left, right, above, below = padded[1:-1, :-2], padded[1:-1, 2:], padded[:-2, 1:-1], padded[2:, 1:-1]
    jump = np.maximum.reduce([np.abs(centre - left), np.abs(centre - right), np.abs(centre - above), np.abs(centre - below)])
    bend = np.maximum(np.abs(left + right - 2 * centre), np.abs(above + below - 2 * centre))
    pixel = 2.0 * scale / rows                                         # millimetres per rendered pixel
    outline = (jump > max(0.30, 2.5 * pixel)) | (bend > 0.55 * pixel)
    grown = outline.copy()
    grown[1:, :] |= outline[:-1, :]
    grown[:, 1:] |= outline[:, :-1]
    colours[grown] = np.array([26, 26, 28], dtype=np.float32)
    image = Image.fromarray(colours.astype(np.uint8)).resize((width, height), Image.LANCZOS)

    # where a point in space lands in the picture (orthographic: no perspective to undo)
    across = np.cross(-eye, np.array(up, dtype=float))
    across /= np.linalg.norm(across)
    upward = np.cross(across, -eye)

    def project(point):
        offset = np.array(point, dtype=float) - np.array(focus, dtype=float)
        pixels_per_mm = height / (2.0 * scale)
        return width / 2 + float(offset @ across) * pixels_per_mm, height / 2 - float(offset @ upward) * pixels_per_mm

    return image, project


def trimmed(image, margin=20):
    """Cut the white border down to a margin."""
    pixels = np.asarray(image)
    used = np.argwhere(pixels.min(axis=2) < 250)
    top, left = used.min(axis=0)
    bottom, right = used.max(axis=0)
    box = (max(0, left - margin), max(0, top - margin), min(image.width, right + margin), min(image.height, bottom + margin))
    return image.crop(box), box


# ---------------------------------------------------------------------------------------------
# The three pictures
# ---------------------------------------------------------------------------------------------
VIEW = (-0.62, -0.95, 0.82)            # from the front left, above: the USB-C edge is at the back
CENTRE = (design.BOARD_LENGTH / 2, design.BOARD_WIDTH / 2, 5.0)


def picture_mount(models):
    scene = Scene().add(models["mount"], PRINTED)
    image, _ = render(scene, 1800, 1300, VIEW, 50.0, CENTRE)
    image, _ = trimmed(image, 30)
    image.save(IMAGES / "TinyFan2350_DIN_Mount.png")
    print("wrote", IMAGES / "TinyFan2350_DIN_Mount.png", image.size)


def picture_assembly(models):
    scene = build_scene(models)
    image, _ = render(scene, 1800, 1400, VIEW, 66.0, (CENTRE[0], CENTRE[1], 6.0))
    image, _ = trimmed(image, 30)
    image.save(IMAGES / "TinyFan2350_DIN_Mount_Assembly.png")
    print("wrote", IMAGES / "TinyFan2350_DIN_Mount_Assembly.png", image.size)


def picture_parts(models, have_clip):
    width, height = 2320, 1430
    figure, axes = art.new_sheet(width, height)
    art.label(axes, 40, 54, "TinyFan2350 v1.4 DIN rail mount", size=40)

    def place(image, x, y, z=2):
        axes.imshow(np.asarray(image), extent=[x, x + image.width, y + image.height, y], zorder=z, interpolation="lanczos")

    # exploded view with its labels
    exploded, project = render(build_scene(models, exploded=True), 1500, 1500, VIEW, 86.0, (CENTRE[0], CENTRE[1], 18.0))
    exploded, box = trimmed(exploded, 10)
    origin_x, origin_y = 30 - box[0], 96 - box[1]
    place(exploded, 30, 96)

    def at(point):
        x, y = project(point)
        return origin_x + x, origin_y + y

    label_x = 1010
    board_z = design.STANDOFF_TOP_Z
    hole = design.BOARD_HOLES[1]                    # the corner nearest to the labels (fan side, RGB end)
    clip_screw = design.CLIP_SCREWS[1]
    callouts = [
        ("4x M3x6 screw", "", at((hole[0], hole[1], board_z + PCB_THICKNESS + WASHER_THICKNESS + EXPLODED["board_screws"] + 1.5))),
        ("4x M3 non-conductive washer", "(nylon or rubber, under the screw heads: mandatory)", at((hole[0] + 3.3, hole[1], board_z + PCB_THICKNESS + EXPLODED["washers"] + 0.4))),
        ("TinyFan2350 v1.4", "", at((design.BOARD_LENGTH - 0.5, 34.0, board_z + EXPLODED["board"] + 0.8))),
        ("4x M3 heat-set insert", "(M3 x D4.6 x L4.0)", at((hole[0] + 2.2, hole[1], design.INSERT_SEAT_Z - 2.0 + EXPLODED["mount_inserts"]))),
        ("2x M3x6 screw", "", at((clip_screw[0] + 2.7, clip_screw[1], design.SPINE_TOP_Z + EXPLODED["clip_screws"]))),
        ("TinyFan2350_DIN_Mount.stl", "", at((design.BOARD_LENGTH + 0.8, 24.0, 1.5))),
        ("2x M3 heat-set insert", "", at((clip_screw[0] + 2.2, clip_screw[1], -2.0 + EXPLODED["clip_inserts"]))),
        ("DIN rail clip, heat insert version", "(Printables 537942, by Maxstupo)", at((design.CLIP_CENTRE_X + 8.6, 12.0, EXPLODED["clip"] - 3.0))),
    ]
    callouts.sort(key=lambda item: item[2][1])
    label_y = 150.0
    for name, note, anchor in callouts:
        label_y = max(label_y + 92, anchor[1] - 30)
        art.leader(axes, [anchor, (label_x - 14, label_y), (label_x + 12 + 15.5 * len(name), label_y)])
        art.label(axes, label_x, label_y - 20, name, size=24)
        if note:
            art.label(axes, label_x, label_y + 22, note, size=15, colour=art.NOTE)

    # the assembly from three sides
    column_x, column_width = 1560, 730
    views = [
        (VIEW, (0, 0, 1), 46.0, 520, "short"),
        ((-1.0, 0.0, 0.0), (0, 0, 1), 30.0, 330, "short"),
        ((-0.62, -0.95, -0.9), (0, 0, 1), 46.0, 520, False),
    ]
    y = 100
    for direction, up, scale, picture_height, with_rail in views:
        scene = build_scene(models, rail=with_rail)
        image, _ = render(scene, column_width, picture_height, direction, scale, (CENTRE[0], CENTRE[1], 3.0), up=up)
        image, _ = trimmed(image, 8)
        place(image, column_x + (column_width - image.width) / 2, y)
        y += image.height + 30
    art.label(axes, column_x + column_width / 2, y + 14, "The fixed hook goes to the USB-C side,", size=17, ha="center", colour=art.NOTE)
    art.label(axes, column_x + column_width / 2, y + 44, "the spring latch to the RGB side.", size=17, ha="center", colour=art.NOTE)
    if not have_clip:
        art.label(axes, column_x + column_width / 2, y + 84, "(the clip is drawn as a plain block)", size=15, ha="center", colour=art.NOTE)

    art.save_sheet(figure, IMAGES / "TinyFan2350_DIN_Mount_BOM.png")


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--clip", help="din_clip_heat_insert.stl from Printables 537942")
    parser.add_argument("--board-glb", help="the board exported with kicad-cli pcb export glb --user-origin 317.3x292.5mm")
    parser.add_argument("--kicad-cli", default=r"C:\Program Files\KiCad\10.0\bin\kicad-cli.exe")
    arguments = parser.parse_args()
    with tempfile.TemporaryDirectory() as folder:
        glb = arguments.board_glb or export_board(arguments.kicad_cli, folder)
        models = {
            "mount": polydata_of(design.build_mount()),
            "board": board_model(glb),
            "clip": clip_model(arguments.clip),
            "rail": rail_model(),
            "rail_short": rail_model(112.0),
            "board_screw": screw_model(6.0),
            "clip_screw": screw_model(6.0),
            "washer": ring_model(7.0, 3.2, WASHER_THICKNESS),
            "insert": ring_model(4.6, 2.5, 4.0),
        }
    picture_mount(models)
    picture_assembly(models)
    picture_parts(models, bool(arguments.clip))


if __name__ == "__main__":
    main()
