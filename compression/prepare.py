"""Priprava slike za interpolativno kodiranje (FLoCIC koraki 1-3) in obratno.

prepare_image(img)  -> PreparedImage (kumulativne vsote za vsak kanal + metapodatki)
restore_image(prep) -> izvirna slika (uint8), bit za bitom enaka

Vmesnik za interpolativno kodiranje (korak 4):
    za vsak kanal se zakodira prep.channels[i].sums
    glava potrebuje: width, height, mode, ter za vsak kanal sums[0], sums[-1], len(sums)
"""

from dataclasses import dataclass, field

import numpy as np

from .color import merge_channels, split_channels, to_array
from .mapping import cumulative_sums, inverse_cumulative_sums, map_errors, unmap_errors
from .predictor import predict_errors, reconstruct_from_errors


@dataclass
class PreparedChannel:
    sums: np.ndarray

    @property
    def first(self) -> int:
        return int(self.sums[0])

    @property
    def last(self) -> int:
        return int(self.sums[-1])

    @property
    def count(self) -> int:
        return int(self.sums.size)


@dataclass
class PreparedImage:
    width: int
    height: int
    mode: str
    channels: list = field(default_factory=list)


def prepare_channel(channel: np.ndarray) -> PreparedChannel:
    errors = predict_errors(channel)
    return PreparedChannel(sums=cumulative_sums(map_errors(errors)))


def restore_channel(prepared: PreparedChannel, width: int, height: int) -> np.ndarray:
    errors = unmap_errors(inverse_cumulative_sums(prepared.sums))
    return reconstruct_from_errors(errors, width, height)


def prepare_image(image, mode: str = "decorr") -> PreparedImage:
    arr = to_array(image)
    height, width = arr.shape[:2]
    if arr.ndim == 2:
        mode = "gray"
    channels = [prepare_channel(ch) for ch in split_channels(arr, mode)]
    return PreparedImage(width=width, height=height, mode=mode, channels=channels)


def restore_image(prepared: PreparedImage) -> np.ndarray:
    channels = [
        restore_channel(ch, prepared.width, prepared.height) for ch in prepared.channels
    ]
    return merge_channels(channels, prepared.mode)
