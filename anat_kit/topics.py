"""Which template makes a topic, checked before any model is called.

    python anat_kit/topics.py '역류성식도염'      # prints the template and its command, or exits 1 with what is supported

A cold Sonnet run on 2026-11-29 only learned after two model calls that no template made its topic.
templates/topics.json names each template's topics; a topic matches when one of the keywords is in it.
"""
import json
import sys
from pathlib import Path

CATALOG = Path(__file__).resolve().parent / 'templates/topics.json'


def catalog():
    return json.loads(CATALOG.read_text())['templates']


def template_for(topic):
    """Name of the template whose keywords the topic contains, or None."""
    squeezed = ''.join(topic.split()).lower()
    for name, entry in catalog().items():
        if any(''.join(k.split()).lower() in squeezed for k in entry['topics']):
            return name
    return None


def supported():
    return '; '.join(f"{name}: {', '.join(e['topics'])}" for name, e in catalog().items())


def require(template, topic):
    """Raise before any render or model call when `template` does not make `topic`."""
    found = template_for(topic)
    if found != template:
        hint = f"the catalog gives it to '{found}' ({catalog()[found]['run']})" if found else 'no template makes it; it needs its own geometry, shots and sources first (RUNBOOK, "A new topic")'
        raise ValueError(f"Topic {topic!r} is not a '{template}' topic: {hint}. Supported: {supported()}")


if __name__ == '__main__':
    name = template_for(sys.argv[1])
    if not name:
        print('no template makes this topic. Supported:', supported()); sys.exit(1)
    print(name, '->', catalog()[name]['run'])
