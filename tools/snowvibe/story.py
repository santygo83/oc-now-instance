"""Load a story markdown file: its params block, its kind, and the names it prescribes."""
import re
from pathlib import Path

import yaml

KINDS = ("portal", "item", "flow", "attach", "pages", "portal_assemble")
EXPLICIT = ("pages", "portal_assemble")  # kinds a story must name in params.story_kind


class StoryError(Exception):
    pass


class Story:
    def __init__(self, path, text, params):
        self.path = Path(path)
        self.text = text
        self.params = params
        m = re.match(r"EPIC_(\d+)_STORY_(\d+)_", self.path.name)
        if not m:
            raise StoryError("file name must look like EPIC_<n>_STORY_<nnn>_<name>.md, got " + self.path.name)
        self.epic, self.number = int(m.group(1)), m.group(2)
        self.id = "EPIC_%d_STORY%s" % (self.epic, self.number)  # used in update set and config file names
        self.kind = self._kind()

    def _kind(self):
        p = self.params
        if "story_kind" in p:
            if p["story_kind"] not in EXPLICIT:
                raise StoryError("story_kind must be one of %s, got %r" % (list(EXPLICIT), p["story_kind"]))
            return p["story_kind"]
        if "portal" in p and "branding" in p:
            return "portal"
        if "variables" in p and "item" in p and "catalog" in p:
            return "item"
        if "flow" in p and "approval" in p:
            return "flow"
        if "test_order" in p:
            return "attach"
        raise StoryError("cannot tell what kind of story this is (no portal, item, flow or test_order parameters)")

    def update_set_name(self, stage=None, date=None):
        """The update set name this story prescribes, with today's date unless one is given."""
        import datetime
        date = date or datetime.date.today().strftime("%Y%m%d")
        if self.kind in ("portal", "portal_assemble"):
            pattern = self.params["governance"]["update_set_pattern"]
            return pattern.replace("{date}", date).replace("{stage}", stage)
        if self.kind == "pages":
            return self.params["page_set"]["update_set_pattern"].replace("{date}", date)
        m = re.search(r"Update set:\s*`([^`]+)`", self.text)
        if not m:
            raise StoryError("story has no 'Update set:' line under Naming and files")
        return m.group(1).replace("<YYYYMMDD>", date)

    def config_file(self, stage=None):
        """config/ file name this story prescribes (portal: one per stage)."""
        if self.kind in ("portal", "portal_assemble"):
            m = re.search(r"config/(EPIC_\d+_STORY\d+)_<stage>\.yaml", self.text)
            prefix = m.group(1) if m else self.id
            return "config/%s_%s.yaml" % (prefix, stage)
        m = re.search(r"Config record:\s*`(config/[^`]+\.yaml)`", self.text)
        if not m:
            raise StoryError("story has no 'Config record:' line under Naming and files")
        return m.group(1)


def load(path):
    path = Path(path)
    if not path.exists():
        raise StoryError("no such file: %s" % path)
    text = path.read_text(encoding="utf-8").replace("\r\n", "\n")
    blocks = re.findall(r"```yaml\n(.*?)```", text, re.S)
    if not blocks:
        raise StoryError("no ```yaml params block found")
    try:
        data = yaml.safe_load(blocks[0])
    except yaml.YAMLError as e:
        raise StoryError("params block is not valid YAML: %s" % e)
    if not isinstance(data, dict) or "params" not in data:
        raise StoryError("the yaml block must start with 'params:'")
    return Story(path, text, data["params"])


def find(repo_root, ref, near=None):
    """Resolve 'EPIC_8_STORY_001', a prefix of a file name, or a path to a story file. near: a story whose own folder is
    searched first (a story that names another story, such as a test fixture, finds it next to itself)."""
    p = Path(ref)
    if p.exists():
        return p
    folders = ([Path(near).parent] if near else []) + [Path(repo_root) / f for f in ("Open_Stories", "Completed_Stories")]
    for folder in folders:
        hits = sorted(folder.glob(ref + "_*.md"))
        if hits:
            return hits[0]
    for folder in folders:
        hits = sorted(folder.glob(ref + "*.md"))
        if hits:
            return hits[0]
    raise StoryError("cannot find a story matching '%s' in Open_Stories or Completed_Stories" % ref)


def related(story, ref):
    """Load a story that this story names (branding_source, depends_on.pages_story)."""
    return load(find(story.path.parents[1], ref, near=story.path))
