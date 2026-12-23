"""Errors with stable codes, so that a script (or an AI) can react to them.

Exit status of the command line: 0 ok, 1 a verification found a difference,
2 the input was refused. The original file is never touched in any case.
"""


class AssetError(Exception):
    """A refused input. `code` is stable, the text explains what to change."""

    def __init__(self, code, message, **details):
        super().__init__(message)
        self.code = code
        self.message = message
        self.details = details

    def __reduce__(self):               # errors cross process borders
        return _rebuild, (self.code, self.message, self.details)

    def __str__(self):
        extra = ''.join(f' {k}={v}' for k, v in self.details.items())
        return f'[{self.code}] {self.message}{extra}'


def _rebuild(code, message, details):
    return AssetError(code, message, **details)


CODES = {
    'E_TRUNCATED': 'the file ends before its own header says it should',
    'E_TRAILING': 'extra bytes after the last record',
    'E_HEADER': 'a header field has a value the engine does not accept',
    'E_LIMIT': 'a count is above what the engine or the format can hold',
    'E_RANGE': 'a coordinate, UV or offset does not fit the 16-bit field',
    'E_INDEX': 'a triangle points to a vertex or UV that does not exist',
    'E_DEGENERATE': 'a triangle has no area',
    'E_JOINT': 'a bone or vertex points to a joint or bone that does not exist',
    'E_WEIGHT': 'a vertex has weights that the engine cannot represent',
    'E_RIG': 'the skeleton in the edited file does not match the native one',
    'E_ANIM': 'an animation is missing or has the wrong number of frames',
    'E_LINK': 'the model takes its frames from another file that is missing',
    'E_TEXTURE': 'a texture has a size, palette or format the engine refuses',
    'E_MISSING': 'a file or asset was not found',
    'E_NAME': 'the name is not a valid SoulFu 8.3 name',
    'E_COLLISION': 'two files would become the same asset',
    'E_UNSUPPORTED': 'this asset or option is outside the supported scope',
    'E_GLB': 'the GLB file is not valid or lacks a required part',
    'E_SIDECAR': 'the metadata file is missing or belongs to another model',
    'E_PROTECTED': 'the target is an original tree and must not be written',
    'E_SDF': 'the data archive is not valid',
    'E_FILE': 'the system could not read or write a file',
    'E_TOOL': 'a program that this command needs is not there',
    'E_NATIVE': 'the game itself refused the asset in the native preview',
    'E_GAMEPLAY': 'a room edit changes collision, objects, walls, waypoints or '
    'the header, and that was not allowed',
    'E_NPC': 'a field of the definition of a resident or object is wrong',
    'E_PERMIT': 'the definition changes how the game plays, and that was not '
    'allowed',
    'E_EFFECT': 'a field of the definition of an effect is wrong',
    'E_BUDGET': 'more than the game can carry next to everything else',
    'E_MATERIAL': 'a field of the definition of a material is wrong',
    'E_SKY': 'the six faces of a sky are not complete or do not fit',
    'E_SCRIPT': 'a script did not compile, or does not come from this tool',
    'E_PLACE': 'nobody can stand or walk there, or it would block the way',
    'E_PATCH': 'the patch file is damaged or was made for another version',
    'E_MANIFEST': 'the staging manifest is not valid or was changed by hand',
}
