"""Validate, export or register the separate, silent dance masters."""
from final_pack import DANCE as PACK, build as export, install as register, main


def build(dest):
    return export(dest, PACK)


def install():
    register(PACK)


if __name__ == '__main__':
    main(PACK)
