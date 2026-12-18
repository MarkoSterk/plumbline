from typing import ClassVar

import yaml

_BASE: type[yaml.SafeLoader] = getattr(yaml, "CSafeLoader", yaml.SafeLoader)
_TIMESTAMP = "tag:yaml.org,2002:timestamp"


class PlainYamlLoader(_BASE):  # type: ignore[misc, valid-type]
    """
    The safe YAML loader, except that dates and times stay text, as they are
    in JSON, so that examples such as ``born: 2026-01-01`` keep their form.
    """

    yaml_implicit_resolvers: ClassVar = {
        first: [(tag, pattern) for tag, pattern in resolvers if tag != _TIMESTAMP]
        for first, resolvers in yaml.SafeLoader.yaml_implicit_resolvers.items()
    }
