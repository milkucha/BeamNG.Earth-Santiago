"""Draw the atlas material through the texture generator and compare its data map with the coverage."""
import numpy as np

from urbiq import atlas as sheets_atlas
from urbiq.signs import atlas
from urbiq.textures import sheets

if __name__ == "__main__":
    print("registered:", atlas.MATERIAL in sheets_atlas.materials())
    rgb, nrm, data = sheets.material_maps(atlas.MATERIAL)
    err = np.abs(data.astype(int) - np.round(atlas.coverage() * 255)).max()
    print(rgb.shape, "colour min", rgb.min(), "max data error", err, "normal", nrm.min(), nrm.max())
