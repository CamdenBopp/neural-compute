"""C preprocessing normalization used only to restrict compiler file access."""
import re

# Strings and character literals must be recognized before comments; otherwise
# fake /* markers inside strings can conceal a real include from the guard.
TOKENS=re.compile(r'"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|/\*.*?\*/|//[^\n]*',re.S)


def normalized_source(source):
    source=re.sub(r'\\\r?\n','',source)
    def replace(match):
        token=match.group()
        if not token.startswith(('/*','//')):return token
        return ''.join('\n' if c=='\n' else ' ' for c in token)
    return TOKENS.sub(replace,source)
