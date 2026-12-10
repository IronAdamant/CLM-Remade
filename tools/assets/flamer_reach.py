"""2.3: spray models (and flame colours) for the flamer range legendaries (Cookin' ... Infernal).

A flamer's visible stream is the spray model each flame burst carries (the PROJ's model), not the weapon's range:
a projectile that flies further keeps the vanilla-length flame and leaves a gap. Each tier stretches the vanilla Long
spray (flamer_xl.py) to cover its range; tested in game 2026-12-10 for 1536/4x, 2048/6x, 3072/9x, 4096/12x.
Scorchin', Meltin' and Infernal also get their own flame colour: the vanilla flame gradient (FlameThrowerGrad01.dds)
with its hue rotated, as tools/assets/laser_colors.py does for lasers. Most of the visible fire is not the spray's own
ribbon but two add-on nodes it attaches by index (first in-game test, 2026-12-10: still orange): 213, the particle
fire MPSFlamerSprayLong01.nif, and 196, an orange light. Each colour gets its own of both (ADDN records made by
tools/edits/gen_flamer_reach_23.py at the indexes in ADDONS) and its spray model points at them.

Usage (needs AgentCreationKit on PYTHONPATH and the game installed):
    python tools/assets/flamer_reach.py --game "D:/Steam/steamapps/common/Fallout 4" --out data
Writes Meshes/Effects/CLM/FlamerReach<Name>01.nif, MPSFlamerSpray<Colour>01.nif and the impact models
(IMPACT_MODELS), and Textures/Effects/Gradients/CLM/FlameThrowerGrad<Colour>.dds and the impact gradients.
"""
from __future__ import annotations

import argparse
import colorsys
import struct
import tempfile
from pathlib import Path

from ack.archive import extract_general, extract_textures
from ack.nif import Nif
from ack.nif import scene

from flamer_xl import SRC, stretch_shape, stretch_translation_keys
from laser_colors import patched_model, read_dds_bgra, write_dds_bgra

BS = chr(92)
PARTICLES = BS.join(['meshes', 'effects', 'mpsflamerspraylong01.nif'])
SPRAY_ADDON, LIGHT_ADDON = 213, 196
# colour: (particle fire add-on index, light add-on index); unused by the game, the DLC and CLM (lasers: 1511-1564)
ADDONS = {'Green': (1571, 1581), 'Blue': (1572, 1582), 'Purple': (1573, 1583)}
GRAD = BS.join(['textures', 'Effects', 'Gradients', 'FlameThrowerGrad01.dds'])
# Impacts (third in-game test, 2026-12-10: small orange fires where the coloured flames hit). The Flamer's impact set
# FlameThrowerImpactSet has two impacts (generic surface, actor), both FlameJetImpact.nif, which only attaches add-on
# 45 (MPSFlameJet.nif, the flash of fire on impact); on surfaces it also leaves the hazard
# FlameThrowerImpactFireHazardMed: FXFireMedSmokey01.nif, attaching add-ons 5 (MPSFireMed01.nif, the lingering fire
# with sparks and a light) and 6 (grey smoke, kept). Each colour gets its own copies (records:
# tools/edits/gen_flamer_reach_23.py); their shaders' base colours are neutral, so the gradients carry the colour.
# vanilla gradient (as the models name it) -> CLM file name stem
IMPACT_GRADS = {
    BS.join(['textures', 'effects', 'gradients', 'FireFlameBasic01Grad.dds']): 'FireFlameBasic01Grad',
    BS.join(['textures', 'effects', 'gradients', 'FireFlameBasic01Grad_d.dds']): 'FireFlameBasic01Grad_d',
    BS.join(['textures', 'effects', 'gradients', 'WepLaserRedSparks01.dds']): 'FireSparks',
}
JET_ADDON, FIRE_ADDON = 45, 5
# colour: (impact jet add-on index, lingering fire add-on index); free like ADDONS
IMPACT_ADDONS = {'Green': (1591, 1596), 'Blue': (1592, 1597), 'Purple': (1593, 1598)}
IMPACT_MODELS = {  # vanilla model -> CLM name (with the colour)
    'FlameJetImpact.nif': 'FlameJetImpact{}.nif', 'MPSFlameJet.nif': 'MPSFlameJet{}.nif',
    'FXFireMedSmokey01.nif': 'FXFireMedSmokey{}.nif', 'MPSFireMed01.nif': 'MPSFireMed{}.nif',
}
# name: (stretch, colour name or None, hue rotation in degrees from the vanilla orange)
TIERS = {
    'Cookin': (4, None, 0),
    'Grillin': (6, None, 0),
    'Scorchin': (9, 'Green', 90),
    'Meltin': (12, 'Blue', 190),
    'Infernal': (45, 'Purple', 250),     # 15360: the tested 3x per 1024 extrapolated; untested
}


def recolour(bgra, degrees: float, ref: float = 25):
    """The vanilla gradient with its hue turned, but its cool rows (61-63: the flame's blue base near the nozzle)
    first made warm like the rest, or they came out a second colour (green near the nozzle of the purple flame,
    yellow on the blue one: second in-game test, 2026-12-10). Everything is then one colour family.
    `ref` is the texture's own main hue: the result is centred on 25 + degrees whatever the source (the red laser
    sparks are hue 0, the flames about 25)."""
    f = bgra.astype(float) / 255
    out = bgra.copy()
    for y in range(bgra.shape[0]):
        for x in range(bgra.shape[1]):
            b, g, r, _ = f[y, x]
            h, s, v = colorsys.rgb_to_hsv(r, g, b)
            if h * 360 > 90:                       # cool: blue / violet / cyan base
                h = 25 / 360
            nr, ng, nb = colorsys.hsv_to_rgb((h + (25 - ref + degrees) / 360) % 1, s, v)
            out[y, x, :3] = [round(nb * 255), round(ng * 255), round(nr * 255)]
    return out


def main_hue(bgra) -> float:
    """Median hue in degrees of the coloured pixels (hues above 180 counted as negative: reds wrap round 0)."""
    hues = []
    for b, g, r, _ in bgra.reshape(-1, 4) / 255:
        h, s, v = colorsys.rgb_to_hsv(r, g, b)
        if s > 0.3 and v > 0.3:
            hues.append(h * 360 - 360 if h > 0.5 else h * 360)
    return sorted(hues)[len(hues) // 2]


def clm_tex(stem: str, colour: str) -> str:
    return BS.join(['textures', 'Effects', 'Gradients', 'CLM', f'{stem}{colour}.dds'])


def tinted(src: bytes, degrees: float) -> bytes:
    """Rotate the hue of particle colours set in the model itself. Sixth in-game test (2026-12-10): the ember sparks of
    MPSFireMed01 kept burning orange: their shader maps only alpha through the gradient (no greyscale-to-colour), so
    their colour is the BSPSysSimpleColorModifier's three colours (0.93,0.40,0.15 and so on). Near-white ones stay."""
    nif = Nif(src)
    for i in range(nif.num_blocks):
        if nif.type_of(i) != 'BSPSysSimpleColorModifier':
            continue
        b = bytearray(nif.block(i))
        base = len(b) - 48                   # three RGBA colours end the block
        for k in range(3):
            r, g, bl = struct.unpack_from('<3f', b, base + 16 * k)
            h, sat, v = colorsys.rgb_to_hsv(r, g, bl)
            if sat > 0.2:
                struct.pack_into('<3f', b, base + 16 * k, *colorsys.hsv_to_rgb((h + degrees / 360) % 1, sat, v))
        nif.replace_block(i, bytes(b))
    return nif.to_bytes()


def impacts(tmp: Path, data: Path, out: Path) -> None:
    extract_general(data / 'Fallout4 - Meshes.ba2', ['meshes' + BS + 'effects' + BS + m.lower() for m in IMPACT_MODELS], tmp)
    for ba2 in sorted(data.glob('Fallout4 - Textures*.ba2')):
        extract_textures(ba2, list(IMPACT_GRADS), tmp)
    model = {m: next(tmp.rglob(m.lower())).read_bytes() for m in IMPACT_MODELS}
    grads = {v: read_dds_bgra(next(p for p in tmp.rglob('*.dds') if p.name.lower() == k.split(BS)[-1].lower()))
             for k, v in IMPACT_GRADS.items()}
    for colour, (jet, fire) in IMPACT_ADDONS.items():
        hue = next(h for _, c, h in TIERS.values() if c == colour)
        for stem, img in grads.items():
            write_dds_bgra(out / 'Textures' / 'Effects' / 'Gradients' / 'CLM' / f'{stem}{colour}.dds',
                           recolour(img, hue, main_hue(img)))
        swaps = {k: clm_tex(v, colour) for k, v in IMPACT_GRADS.items()}
        addons = {JET_ADDON: jet, FIRE_ADDON: fire}
        for src, name in IMPACT_MODELS.items():
            new = tinted(patched_model(model[src], swaps, addons=addons), hue)
            used = [p for p in swaps if p.lower().encode('latin1') in model[src].lower()]
            assert all(swaps[p].encode('latin1') in new for p in used), (src, colour)
            (out / 'Meshes' / 'Effects' / 'CLM' / name.format(colour)).write_bytes(new)


# Burning targets (owner, 2026-12-10): the Flamer's on-hit enchantment FlamerFXEnchFireHit puts the shader FireHitFXS
# on its target (palette FireFlameBasic03Grad, particles Fire02SmallFXSP.nif), and its critical effect CritFire
# ("Immolation") burns the body with CritFireFXS (palette CritCharGrad, particles Fire01FXSP.nif) and a spray of
# CritFireBurnSpray impacts (ImpactCritFireBurnSplat.nif: add-on 71, tiny flames with FireFlameBasic01Grad, already
# made for the impacts above; add-on 72 is grey smoke, kept). Records: tools/edits/gen_flamer_reach_23.py.
BURN_GRADS = {
    BS.join(['textures', 'effects', 'gradients', 'FireFlameBasic03Grad.dds']): 'FireFlameBasic03Grad',
    BS.join(['textures', 'effects', 'gradients', 'CritCharGrad.dds']): 'CritCharGrad',
}
SPRAY_FIRE_ADDON = 71
BURN_ADDONS = {'Green': 1601, 'Blue': 1602, 'Purple': 1603}      # tiny flames of the death spray (free like ADDONS)
BURN_MODELS = {  # vanilla model (under meshes) -> CLM name
    BS.join(['effects', 'shaderparticles', 'Fire02SmallFXSP.nif']): 'Fire02SmallFXSP{}.nif',
    BS.join(['effects', 'shaderparticles', 'Fire01FXSP.nif']): 'Fire01FXSP{}.nif',
    BS.join(['effects', 'ImpactCritFireBurnSplat.nif']): 'ImpactCritFireBurnSplat{}.nif',
    BS.join(['effects', 'MPSCritFireSprayTiny.nif']): 'MPSCritFireSprayTiny{}.nif',
}


def burning(tmp: Path, data: Path, out: Path) -> None:
    extract_general(data / 'Fallout4 - Meshes.ba2', ['meshes' + BS + m.lower() for m in BURN_MODELS], tmp)
    for ba2 in sorted(data.glob('Fallout4 - Textures*.ba2')):
        extract_textures(ba2, list(BURN_GRADS), tmp)
    model = {m: next(tmp.rglob(m.split(BS)[-1].lower())).read_bytes() for m in BURN_MODELS}
    grads = {v: read_dds_bgra(next(p for p in tmp.rglob('*.dds') if p.name.lower() == k.split(BS)[-1].lower()))
             for k, v in BURN_GRADS.items()}
    for colour, spray_idx in BURN_ADDONS.items():
        hue = next(h for _, c, h in TIERS.values() if c == colour)
        for stem, img in grads.items():
            write_dds_bgra(out / 'Textures' / 'Effects' / 'Gradients' / 'CLM' / f'{stem}{colour}.dds',
                           recolour(img, hue, main_hue(img)))
        swaps = {k: clm_tex(v, colour) for k, v in {**BURN_GRADS, **IMPACT_GRADS}.items()}
        for src, name in BURN_MODELS.items():
            new = patched_model(model[src], swaps, addons={SPRAY_FIRE_ADDON: spray_idx})
            used = [p for p in swaps if p.lower().encode('latin1') in model[src].lower()]
            assert all(swaps[p].encode('latin1') in new for p in used), (src, colour)
            (out / 'Meshes' / 'Effects' / 'CLM' / name.format(colour)).write_bytes(new)


def clm_grad(colour: str) -> str:
    return BS.join(['textures', 'Effects', 'Gradients', 'CLM', f'FlameThrowerGrad{colour}.dds'])


def stretched(src: bytes, k: float) -> bytes:
    nif = Nif(src)
    for name in ('m_Flames:0', 'm_Refraction:0'):
        stretch_shape(nif, scene.find(nif, name), k)
    mover = scene.find(nif, 'MoverLight')
    t = scene.av(nif, mover).translation
    scene.set_translation(nif, mover, (t[0], t[1] * k, t[2]))
    for i in range(nif.num_blocks):
        if nif.type_of(i) == 'NiTransformData':
            stretch_translation_keys(nif, i, k)
    return nif.to_bytes()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument('--game', required=True)
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    data, out = Path(a.game) / 'Data', Path(a.out)
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        extract_general(data / 'Fallout4 - Meshes.ba2', [SRC, PARTICLES], tmp)
        src = next(tmp.rglob('flamethrowerprojectilespraylong01.nif')).read_bytes()
        particles = next(tmp.rglob('mpsflamerspraylong01.nif')).read_bytes()
        extract_textures(data / 'Fallout4 - Textures1.ba2', [GRAD], tmp)
        grads = list(tmp.rglob('FlameThrowerGrad01.dds'))
        if not grads:
            for ba2 in sorted(data.glob('Fallout4 - Textures*.ba2')):
                extract_textures(ba2, [GRAD], tmp)
            grads = list(tmp.rglob('FlameThrowerGrad01.dds'))
        grad = read_dds_bgra(grads[0])
        (out / 'Meshes' / 'Effects' / 'CLM').mkdir(parents=True, exist_ok=True)
        impacts(tmp, data, out)
        burning(tmp, data, out)
    for name, (k, colour, hue) in TIERS.items():
        model = stretched(src, k)
        if colour:
            write_dds_bgra(out / 'Textures' / 'Effects' / 'Gradients' / 'CLM' / f'FlameThrowerGrad{colour}.dds',
                           recolour(grad, hue))
            spray, light = ADDONS[colour]
            model = patched_model(model, {GRAD: clm_grad(colour)}, addons={SPRAY_ADDON: spray, LIGHT_ADDON: light})
            assert clm_grad(colour).encode('latin1') in model, name
            fire = patched_model(particles, {GRAD: clm_grad(colour)})
            assert clm_grad(colour).encode('latin1') in fire, colour
            (out / 'Meshes' / 'Effects' / 'CLM' / f'MPSFlamerSpray{colour}01.nif').write_bytes(fire)
        path = out / 'Meshes' / 'Effects' / 'CLM' / f'FlamerReach{name}01.nif'
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(model)
        print(path)


if __name__ == '__main__':
    main()
