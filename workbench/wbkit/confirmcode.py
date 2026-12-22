"""The kit's confirmation code: what the owner types at a terminal to confirm a command, shown and checked once.

A command that the owner confirms by typing shows what it would do, with the value that binds it (a digest, a region hash, a
tree hash, a file's SHA-256), and then asks for the first 12 characters of that value. Every such command ends with the same
three lines (``lines``) and reads the answer the same way (``read_matches``), so the owner sees one form everywhere:

    Confirmation code: 3f9a 2c71 b0de  (the first 12 characters of the digest above)
    To upgrade, type the confirmation code and press Enter; the spaces are optional.
    Anything else cancels and writes nothing.

The answer is read after typed-ahead input is discarded, at most ``MAX_ANSWER`` characters of it, so a queued or pasted line
cannot answer before the question is shown. Spaces, tabs and line ends around it and the spaces inside are removed and letters
are compared without case; any other character, and any other length, cancels.

The typed code is friction, not authentication: what keeps an agent from such a command is the deny rule a harness renders for
it. What the code binds, and the check of that value again before anything is written, are the caller's. It imports only the
standard library.
"""

try:
    import termios
except ImportError:  # not POSIX; the kit's safe reader refuses to run there anyway
    termios = None

LENGTH = 12
GROUP = 4
MAX_ANSWER = 200
_HEX = frozenset("0123456789abcdef")
_AROUND = " \t\r\n"  # the white space removed around an answer: ASCII only, so no other character can pad a code


def code_of(value):
    """The code of `value`: its first 12 characters."""
    return value[:LENGTH]


def shown(value):
    """The code as it is shown: three groups of four characters, separated by a space."""
    code = code_of(value)
    return " ".join(code[i:i + GROUP] for i in range(0, len(code), GROUP))


def lines(value, verb, what, nothing):
    """The three lines that end the request: the code and the value it is taken from (`what`, such as ``the digest``), how to
    answer to `verb` (such as ``upgrade`` or ``pin it``), and what a wrong answer leaves undone (`nothing`, such as
    ``writes nothing``)."""
    return ["Confirmation code: %s  (the first %d characters of %s above)" % (shown(value), LENGTH, what),
            "To %s, type the confirmation code and press Enter; the spaces are optional." % verb,
            "Anything else cancels and %s." % nothing]


def prompt(out, value, verb, what, nothing):
    """Write the three lines and the prompt, and flush."""
    out.write("\n".join(lines(value, verb, what, nothing)) + "\n> ")
    out.flush()


def matches(answer, value):
    """Whether `answer` is the code of `value`: spaces, tabs and line ends around it and the spaces inside removed, letters
    compared without case. Never raises; a value too short to have a code, or an answer that is not text, matches nothing."""
    if not isinstance(answer, str) or not isinstance(value, str) or len(value) < LENGTH:
        return False
    typed = answer.strip(_AROUND).replace(" ", "")
    if len(typed) != LENGTH or not typed.isascii():
        return False
    typed = typed.lower()
    code = code_of(value).lower()
    return set(typed) <= _HEX and typed == code


def discard_typed_ahead(stream):
    """Throw away what was typed before the question; a stream with no terminal behind it is left as it is."""
    if termios is None:
        return
    try:
        termios.tcflush(stream.fileno(), termios.TCIFLUSH)
    except (termios.error, AttributeError, OSError, ValueError):
        pass


def read_matches(stdin, value):
    """Discard typed-ahead input, read one bounded answer and say whether it is the code of `value`."""
    discard_typed_ahead(stdin)
    return matches(stdin.readline(MAX_ANSWER), value)
