# Reference: image-to-model examples

Every Python example below is self-contained and was run headless with `freecadcmd` on FreeCAD 26.3.0; its asserts hold
the values it gave there. The measuring examples use a synthetic image made in memory, so the true sizes are known: a
dark part of 64 x 48 mm with a 16 mm hole, and a reference bar of 50 mm, drawn at 10 pixels per millimetre.

## Measure the part, the hole and the scale

```python
# run: headless
import numpy as np
from PIL import Image
from scipy import ndimage


def synthetic_image():
    """Dark part 640 x 480 px with a hole of 160 px, and a 500 px reference bar below it, on white."""
    img = np.full((700, 900), 255, dtype=np.uint8)
    img[30:510, 100:740] = 0                               # the part: 64 x 48 mm at 10 px/mm
    rows, cols = np.ogrid[:700, :900]
    img[(cols - 420) ** 2 + (rows - 270) ** 2 <= 80 ** 2] = 255      # the hole: 16 mm across
    img[600:620, 100:600] = 0                              # the reference bar: 50 mm
    return Image.fromarray(img)


im = np.asarray(synthetic_image().convert("L"), dtype=float)
mask = im < 128                              # dark pixels; tune the threshold per image and check it by eye


def bbox(m):
    ys, xs = np.nonzero(m)
    return xs.min(), ys.min(), xs.max() + 1, ys.max() + 1


REF_MM = 50.0                                # the real length of the reference object
ref = mask.copy()
ref[:560] = False                            # the reference bar sits below row 560
part = mask.copy()
part[560:] = False
rx0, _, rx1, _ = bbox(ref)
px_per_mm = (rx1 - rx0) / REF_MM
assert px_per_mm == 10.0

x0, y0, x1, y1 = bbox(part)
assert (round((x1 - x0) / px_per_mm, 2), round((y1 - y0) / px_per_mm, 2)) == (64.0, 48.0)

holes = ndimage.binary_fill_holes(part) & ~part       # light pixels enclosed by the part
labels, count = ndimage.label(holes)
assert count == 1
ys, xs = np.nonzero(labels == 1)
diameter = 2 * np.sqrt(len(xs) / np.pi) / px_per_mm
cx, cy = (xs.mean() - x0) / px_per_mm, (ys.mean() - y0) / px_per_mm
assert (round(diameter, 2), round(cx, 2), round(cy, 2)) == (15.99, 32.0, 24.0)    # from the top left; true 16.0
```

## Image coordinates are upside down

```python
# run: headless
import numpy as np

px_per_mm = 10.0
mask = np.zeros((480, 640), dtype=bool)      # the part: 64 x 48 mm. Row 0 is the TOP of the image.
mask[40:70, 300:340] = True                  # a feature 4 mm to 7 mm below the top edge
rows, cols = np.nonzero(mask)
height_mm = mask.shape[0] / px_per_mm
y_down = rows.mean() / px_per_mm             # measured from the top, Y pointing down
y_up = height_mm - y_down                    # FreeCAD's Y points up: measure from the bottom
assert (round(y_down, 2), round(y_up, 2)) == (5.45, 42.55)
assert round(height_mm - 4.0, 2) == 44.0     # the feature's upper edge, 4 mm below the top, is at Y = 44.0
```

## A reference image in the document

```python
# run: headless
import os
import shutil
import tempfile

import FreeCAD as App
import numpy as np
from PIL import Image

img = np.full((700, 900), 255, dtype=np.uint8)
img[30:510, 100:740] = 0

folder = tempfile.mkdtemp()
path = os.path.join(folder, "photo.png")
Image.fromarray(img).save(path)
doc = App.newDocument("Ref")
plane = doc.addObject("Image::ImagePlane", "FrontPhoto")
plane.ImageFile = path
plane.XSize = 90.0                           # the image width in mm: 900 px / 10 px per mm
plane.YSize = 70.0                           # the image height in mm
doc.recompute()
assert plane.TypeId == "Image::ImagePlane" and plane.State == ["Up-to-date"]
assert (plane.XSize.Value, plane.YSize.Value) == (90.0, 70.0)
shutil.rmtree(folder)
```

## Compare two outlines numerically

```python
# run: headless
import numpy as np

a = np.zeros((100, 100), dtype=bool)
b = np.zeros((100, 100), dtype=bool)
a[20:80, 20:80] = True                       # the reference outline
b[25:85, 20:80] = True                       # the model's outline, shifted down by 5 pixels
intersection = (a & b).sum()
union = (a | b).sum()
assert round(intersection / union, 4) == 0.8462        # one when they match exactly
```
