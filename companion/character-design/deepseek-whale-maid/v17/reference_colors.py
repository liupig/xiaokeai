"""Extract only the painted hair colors from the two hair design crops."""
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import distance_transform_edt, gaussian_filter, binary_erosion

folder = Path(__file__).parent
source = folder.parent/'v15'
maps = {}
for side, name in [('front','正面'),('side','侧面')]:
    image = Image.open(source/f'脸侧设定{name}.png').convert('RGB')
    if side == 'front':
        image = image.rotate(-6.5, Image.BICUBIC, center=(196,193))
    palette = np.asarray(image).astype(float)
    mask = Image.new('L', image.size)
    pen = ImageDraw.Draw(mask)
    if side=='front':
        # Two strips down the cheeks and the unbroken frontal fringe above them.
        polygons = [[(199,47),(239,57),(269,83),(291,122),(295,174),(286,212),(264,235),(241,243),(259,218),(266,181),(248,155),(227,128),(220,164),(206,189),(193,196),(178,193),(169,169),(164,127),(153,156),(139,180),(131,193),(140,220),(151,240),(126,225),(105,204),(99,171),(103,138),(119,100),(145,72),(171,55)],
                    [(116,219),(139,239),(148,252),(141,320),(129,352),(100,389),(88,398),(125,326)],
                    [(259,240),(280,220),(282,263),(274,320),(299,399),(271,371),(256,335),(252,300)]]
    else:
        polygons = [[(142,54),(170,53),(193,74),(208,107),(214,135),(210,160),(199,184),(204,202),(186,226),(165,240),(147,243),(163,220),(168,187),(155,177),(136,162),(115,130),(111,173),(114,193),(101,210),(88,204),(74,181),(71,152),(78,121),(96,87),(118,66)],
                    [(242,37),(279,46),(313,70),(336,111),(350,176),(350,191),(288,162),(276,138),(248,130),(241,94)],
                    [(205,220),(218,219),(211,261),(192,300),(157,339),(113,384),(106,396),(116,369),(160,309),(186,269)]]
    for poly in polygons: pen.polygon(poly,fill=255)
    r,g,b = palette.transpose(2,0,1)
    valid = binary_erosion((np.array(mask)>0)&(b-r>.21*b)&(b-g>.20*b)&(g>.91*r)&(b>58))
    distance,nearest = distance_transform_edt(~valid,return_indices=True)
    colors = palette[tuple(nearest)]
    # Keep narrow rim glints local and fade to the fiber material past the
    # traced areas instead of extending a band of highlight across the back.
    value = gaussian_filter(.72*colors[:,:,1]+.28*colors[:,:,0],2.7)
    stops = [19,40,67,99,139,185,235]
    ink = np.array([[31,33,81],[43,46,109],[59,67,146],[82,90,177],
                    [108,124,206],[140,157,225],[163,180,236]])
    rgb = np.stack([np.interp(value,stops,channel) for channel in ink.T],-1)
    coverage = np.clip(1-distance/15,0,1)
    maps[side] = np.dstack((rgb,255*coverage)).astype('uint8')
np.savez_compressed(folder/'色卡.npz',**maps)
