"""Values worked out from the stored ones, and what editing them changes."""
from bpy.props import FloatProperty

from . import corner, geometry, layout, paths, railing
from .geometry import FULL_TURN
from .mesh import batch, on_change


_CURVED_BASES = (geometry.SLAB, geometry.INVERTED)


def handle(prop, name=None):
    """Value of an arrow, in world units."""
    name = name or prop

    def factor(self):
        # Flat and curved stairs grow to both sides, circular ones only outwards.
        half = name == "width" and self.shape in (paths.STRAIGHT, paths.CURVED)
        return layout.handle_scale(self, name) * (0.5 if half else 1.0)

    def get(self):
        return getattr(self, prop) * factor(self)

    def set_(self, value):
        setattr(self, prop, value / factor(self))

    return FloatProperty(get=get, set=set_, options={'HIDDEN', 'SKIP_SAVE'})


def set_bezier(self, context):
    # The first time, the handles copy the curve there was, so nothing jumps.
    if self.bezier and not self.bezier_ready:
        route = paths.ArcPath(self.length, self.width, self.curvature)
        if self.start_bend or self.end_bend:
            route = paths.BentPath(self.length, self.width, self.curvature,
                                   self.start_bend, self.end_bend)
        with batch(self):
            self.start_handle, self.end_handle = paths.handles_of(route)
            self.bezier_ready = True
    else:
        on_change(self, context)


def set_rail_custom(self, context):
    # The first time, each rail keeps the height it had.
    if self.rail_custom and not self.rail_custom_ready:
        with batch(self):
            values = railing.rail_heights(self.rail_count, self.rail_height) if self.rail_count else []
            spare = (0.25, 0.75, 0.125, 0.375, 0.625, 0.875, 0.1875, 0.5)
            values += [self.rail_height * part for part in spare[:railing.MAX_RAILS - len(values)]]
            for i, value in enumerate(values):
                setattr(self, "rail_height_%d" % (i + 1), value)
            self.rail_custom_ready = True
    else:
        on_change(self, context)


def set_corner_angle(self, context):
    """All the way round there are no railings; they come back when it opens again."""
    full = corner.is_full(self.corner_angle)
    with batch(self):
        if full and not self.corner_closed:
            self.corner_closed = True
            self.corner_railed = self.use_railing
            self.use_railing = False
        elif not full:
            if self.corner_closed:
                self.corner_closed = False
                self.use_railing = self.corner_railed
            # Where it goes back to when closed.
            self.corner_before = self.corner_angle


def get_corner_full(self):
    return corner.is_full(self.corner_angle)


def set_corner_full(self, value):
    if value:
        self.corner_angle = corner.MAX_ANGLE
    else:
        self.corner_angle = self.corner_before or corner.QUARTER_TURN


def get_turns(self):
    return self.sweep / FULL_TURN


def set_turns(self, value):
    """More or fewer turns at the same distance from each other."""
    pitch = self.pitch
    with batch(self):
        self.sweep = min(max(value * FULL_TURN, paths.MIN_SWEEP), paths.MAX_TURNS * FULL_TURN)
        self.height = pitch * self.turns


def get_pitch(self):
    return self.height * FULL_TURN / self.sweep


def set_pitch(self, value):
    self.height = value * self.sweep / FULL_TURN


def get_curved_base(self):
    # The field is only shown for circular stairs; elsewhere the base may be solid.
    base = layout.effective_base(self)
    return _CURVED_BASES.index(base) if base in _CURVED_BASES else 0


def set_curved_base(self, value):
    self.base_type = _CURVED_BASES[value]


def get_end_wall(self):
    lift = layout.lift(self)
    return lift + geometry.clamp_margin_end(self.margin_end, lift, self.height)


def set_end_wall(self, value):
    lift = layout.lift(self)
    self.margin_end = min(max(value, 0.0), lift + self.height) - lift
