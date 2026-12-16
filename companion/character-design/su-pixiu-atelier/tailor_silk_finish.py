"""Finish the cut cloth using its registered 190 and 200 pattern charts."""
from pathlib import Path

import cv2
import numpy as np
from PIL import Image


def ramp(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def refine(textures):
    width, height = 768, 1536
    y, x = np.mgrid[:height, :width]
    t, u = y / (height - 1), x / (width - 1)

    def read(name):
        with Image.open(textures / name) as image:
            return np.asarray(image.convert('RGB').resize((width, height), Image.LANCZOS), dtype='f')

    def write(name, pixels):
        image = Image.fromarray(np.uint8(np.clip(pixels, 0, 255)))
        if name.endswith('.jpg'):
            image.save(textures / name, quality=97, subsampling=0)
        else:
            image.save(textures / name)

    # The sleeve chart has both faces of the bell registered around its circumference.
    # Recover the curls visible in 190 without transferring purple shoulder cloth or skin.
    satin = read('190-cuff-satin.png')
    base = read('tailored-ivory.jpg')
    luma = satin @ np.array([.23, .65, .12])
    field = np.clip(cv2.GaussianBlur(luma, (0, 0), 2.6) - 214, -59, 34)
    piping = ramp((base[:, :, 0] - base[:, :, 2] - 23) / 35)
    old_gold = ramp((satin[:, :, 0] - satin[:, :, 2] - 23) / 32)
    old_gold *= ramp((satin[:, :, 1] - satin[:, :, 2] - 6) / 19)
    inner = ramp(t / .12) * ramp((1 - t) / .04)
    weave = np.sin(.92 * x + .35 * np.sin(y * .019)) * np.cos(.48 * y)
    satin_face = base + (field * .92 * (1 - piping) + .7 * weave)[:, :, None]
    amount = (.43 * old_gold * inner * (1 - piping))[:, :, None]
    write('tailored-ivory.jpg', satin_face * (1 - amount) + np.array([178, 143, 100]) * amount)
    channels = read('yuexiao-tailored-ivory-finish.png')
    channels[:, :, 0] += .24 * field
    channels[:, :, 1] -= .44 * np.maximum(field, 0) + 18 * old_gold
    channels[:, :, 2] = np.maximum(channels[:, :, 2], 132 * old_gold * inner)
    write('yuexiao-tailored-ivory-finish.png', channels)

    # Use the front gore's own registered UV chart. The start of the embroidery
    # sits below the crossover and the lower silk carries a plum and pearl return.
    chart = read('200-front-skirt.jpg')
    r, g, b = chart.transpose(2, 0, 1)
    field = ramp((t - .14) / .11) * ramp(u / .13) * ramp((1 - u) / .12)
    gold = ramp((g - b - 4) / 18) * ramp((g - 48) / 64) * ramp((r - b - 20) / 27)
    plum = ramp((b - g - 1.8) / 17) * ramp((g - 48) / 54)
    pearl = ramp((np.minimum(g, b) - 86) / 75) * ramp((t - .51) / .24)
    gold *= field
    plum *= (1 - gold) * field
    pearl *= (1 - gold) * field
    dye = np.array([116, 24, 31])
    # Low-frequency value changes retain the drape while preventing the overlapping
    # hip veil and sash in the full figure from bleeding into the skirt texture.
    drape = cv2.GaussianBlur(np.clip(r * .32 + g * .52 + b * .16, 32, 102), (0, 0), 9)
    ratio = np.clip(.97 + .007 * (drape - 65), .73, 1.22)
    ratio = 1 + (ratio - 1) * ramp((t - .1) / .17)
    face = dye * ratio[:, :, None] + .7 * weave[:, :, None]
    for mask, color in [(plum * .77, [153, 92, 128]), (pearl * .80, [223, 189, 206]),
                        (gold * .91, [208, 170, 117])]:
        face = face * (1 - mask[:, :, None]) + np.array(color) * mask[:, :, None]
    write('tailored-front-wine.jpg', face)
    write('yuexiao-tailored-front-wine-finish.png',
          np.stack([127 + 38 * gold + 15 * plum + 3 * weave,
                    141 - 58 * gold - 13 * pearl + 3 * weave, 8 + 184 * gold], axis=2))

    # Large transparent ribbons read as plain bands if they have the same value
    # across their width. Shade their rolled edges and narrow warp creases.
    for name, depth in [('lilac', .70), ('blush', 1.0)]:
        file = 'tailored-' + name + '.jpg'
        cloth = read(file)
        a = u + .108 * np.sin(4.1 * t + .3) + .045 * np.sin(10 * t)
        fold = 9 * np.sin(7.4 * a - 1.6 * t) - 13 * np.cos(16.4 * a + 2.1 * t)
        fold += 10 * np.exp(-((a - .53 + .16 * t) / .036) ** 2)
        margin = np.exp(-(u / .023) ** 2) + np.exp(-((1 - u) / .023) ** 2)
        bias = depth * (fold - 15 * margin) + .6 * weave
        write(file, cloth + bias[:, :, None] * np.array([.88, 1.0, .95]))


if __name__ == '__main__':
    import sys
    refine(Path(sys.argv[1]).resolve() / 'textures')
