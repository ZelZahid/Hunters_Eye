"""Answering "did something suddenly appear at this spot?" - watching one small patch for a burst.

The question: a small patch of the picture normally holds a steady amount of some kind of pixel
(say "bright and colourless"), and the thing worth reacting to is that amount suddenly jumping
well above its own recent normal. It is handed a patch per frame and answers True / False / None.

WHY ITS OWN DETECTOR: none of the others answers this shape of question. presence.py asks "is
this picture here?", game_state.py "how full is this meter?", sound_match.py the same question as
this one but for sound. Here nothing has a fixed look - what repeats is "much more of this kind
of pixel than a moment ago, right here".

IT KNOWS NOTHING ABOUT ANY GAME. What counts as a pixel of interest (an HSV range) and how big a
jump counts are arguments; wow.py points it at the water under a fishing bobber, where a biting
fish throws up white spray. Pointed at a security camera it answers "did a light come on in that
doorway?" or "did smoke appear over that bin?" with a different range and nothing else changed.

WHY A BASELINE OF ITS OWN, NOT A FIXED COUNT: the normal amount differs per place and moment -
choppy water has white wave crests, calm water almost none (measured on four WoW recordings: a
calm spot held 10-25 such pixels in a 72x72 patch, the same patch over waves 15-40, a bite 100-220).
A fixed count tuned on one is wrong on the other. The baseline is the MEDIAN of the recent counts,
so one odd frame neither shifts it much nor (at a high enough ratio) fires on its own,
and frames that are part of a burst are kept out of it, so a slow burst does not raise its own bar.

BRIGHTNESS RELATIVE TO THE PATCH (value_ratio). A fixed "bright" cut-off (V >= 95) is right for one
light level only: the same scene at 60% brightness - night, a dark zone, a darker monitor setting -
puts every spray pixel under it, and the watcher goes blind. Measured on the four WoW recordings
darkened in software: a fixed 95 saw 9 of 9 bites at full brightness and 0 of 9 at 60%. With
value_ratio set, "bright" means "at least value_ratio times the patch's own median brightness" on
that frame, which scales with the light: 1.6 saw 9 of 9 at 100%, 50% and 30% brightness, with no
false alarm (1.4 fired on wave crests, 1.75 missed a third of the bites in daylight). The median is
of the whole patch, which a burst covers only a few percent of, so a burst does not move its own
bar. Below about 20% brightness the picture has too few levels left and bites start to be lost.

THREE ANSWERS, as everywhere in this project (CLAUDE.md, "None is a third answer"): None while
there is no patch or not yet enough history to judge - never False - so the caller cannot mistake
"has not looked long enough" for "looked, and nothing happened".
"""
from __future__ import annotations

from collections import deque

import cv2 as cv
import numpy as np


class SpotWatcher:
    """One spot, watched frame by frame. feed() a BGR patch each frame; reset() when the spot moves.

    pixel_low / pixel_high: the HSV range (OpenCV's 0-180 hue) of the pixels that are counted.
    ratio, margin: a frame "jumps" when its count >= ratio * baseline + margin * patch area.
        The margin is a FRACTION of the patch so the same numbers work at any resolution.
    consecutive: jumping frames needed in a row. 1 by default: a short burst (a fish's spray lasts
        about a quarter of a second) can be only one or two frames at a modest frame rate, and
        asking for two lost 4 of 9 real bites at 12 frames a second. The ratio is what keeps a
        single odd frame out instead (a mouse pointer crossing the patch reached 102 of the 114
        needed at ratio 3; at ratio 2 it fired). Raise it for a source that flickers.
    baseline_frames: how many recent ordinary frames the median baseline is taken over.
    min_history: frames needed before anything is judged; until then the answer is None.
    value_ratio: None = pixel_low's brightness (V) is used as it is. A number = the lower brightness
        bound is instead value_ratio x the patch's median brightness, worked out per frame, never
        below value_floor - so the same scene darker or brighter counts the same pixels.
    """

    def __init__(self, pixel_low, pixel_high, ratio=3.0, margin=0.0116, consecutive=1,
                 baseline_frames=40, min_history=10, value_ratio=None, value_floor=20):
        self.pixel_low = np.array(pixel_low, dtype=np.uint8)
        self.pixel_high = np.array(pixel_high, dtype=np.uint8)
        self.value_ratio = None if value_ratio is None else float(value_ratio)
        self.value_floor = int(value_floor)
        self.value_low = None     #the brightness bound the latest count used (for logs and tests)
        self.ratio = float(ratio)
        self.margin = float(margin)
        self.consecutive = max(1, int(consecutive))
        self.min_history = max(1, int(min_history))
        self._history = deque(maxlen=max(self.min_history, int(baseline_frames)))
        self._streak = 0
        self.fired = False        #True once a burst was reported, until reset()
        self.last = None          #(count, baseline, needed) of the latest frame, for logs and tests

    def reset(self):
        """Forget everything - the spot moved, or a new one is being watched."""
        self._history.clear()
        self._streak = 0
        self.fired = False
        self.last = None

    def count(self, patch_bgr):
        """How many pixels of the patch are in the range - the one number everything is built on."""
        hsv = cv.cvtColor(patch_bgr, cv.COLOR_BGR2HSV)
        low = self.pixel_low
        if self.value_ratio is not None:
            level = float(np.median(hsv[:, :, 2]))
            low = low.copy()
            low[2] = int(min(int(self.pixel_high[2]), max(self.value_floor, round(self.value_ratio * level))))
        self.value_low = int(low[2])
        return int(cv.countNonZero(cv.inRange(hsv, low, self.pixel_high)))

    def feed(self, patch_bgr):
        """True on the frame a burst is confirmed, False when watched and calm, None = cannot tell.

        Reports a burst ONCE: after that it answers False until reset(), because the caller acts
        on the first report and a second one from the same burst would act twice.
        """
        if patch_bgr is None or patch_bgr.size == 0 or patch_bgr.ndim != 3:
            return None
        count = self.count(patch_bgr)
        area = patch_bgr.shape[0] * patch_bgr.shape[1]
        if len(self._history) < self.min_history:
            self._history.append(count)
            self.last = (count, None, None)
            return None
        baseline = float(np.median(self._history))
        needed = self.ratio * baseline + self.margin * area
        self.last = (count, baseline, needed)
        if count >= needed:
            self._streak += 1
        else:
            self._streak = 0
            self._history.append(count)   #only ordinary frames shape the baseline
        if self.fired:
            return False
        if self._streak >= self.consecutive:
            self.fired = True
            return True
        return False
