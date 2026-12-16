"""Pure data-science contracts shared by Workstation extraction and review adapters."""
from dataclasses import dataclass
from datetime import date, datetime, timezone
from decimal import Decimal
import hashlib
import json
import re


def stable_id(namespace, *parts):
    if not re.fullmatch(r'[a-z][a-z0-9_.-]*', namespace) or not parts:
        raise ValueError('Namespace and identity components required')
    if not all(isinstance(part,str) and part for part in parts):
        raise ValueError('Empty or non-text identity component')
    encoded=json.dumps([namespace,*parts],ensure_ascii=False,separators=(',',':')).encode()
    return namespace+':'+hashlib.sha256(encoded).hexdigest()


def source_version(world,work_id,version_key,blob_sha):
    if not re.fullmatch('[a-f0-9]{64}',blob_sha):
        raise ValueError('Invalid source digest')
    return stable_id('source.version',world,work_id,version_key,blob_sha)


def source_entity(world,source_namespace,external_id):
    return stable_id('source.entity',world,source_namespace,external_id)


@dataclass(frozen=True)
class HistoricalInterval:
    earliest: date | None
    latest: date | None
    open_start: bool = False
    open_end: bool = False

    def __post_init__(self):
        if (self.earliest and self.open_start) or (self.latest and self.open_end):
            raise ValueError('Endpoint cannot be both dated and open')
        if self.earliest and self.latest and self.earliest>self.latest:
            raise ValueError('Reversed interval')

    def overlaps(self,other):
        for end,start in [(self.latest,other.earliest),(other.latest,self.earliest)]:
            if end and start and end<start:
                return False
        for interval in (self,other):
            if (interval.earliest is None and not interval.open_start or
                interval.latest is None and not interval.open_end):
                return None
        return True


def utc(value):
    parsed=datetime.fromisoformat(value.replace('Z','+00:00'))
    if parsed.utcoffset() is None:
        raise ValueError('Knowledge time must include timezone')
    return parsed.astimezone(timezone.utc)


def assessment_at(revisions,cutoff):
    """Treat the ledger sequence as a tie-breaker at equal recording times."""
    instant=utc(cutoff)
    visible=[(utc(row['recorded']),row['seq'],row) for row in revisions if utc(row['recorded'])<=instant]
    if len({(t,seq) for t,seq,_ in visible}) != len(visible):
        raise ValueError('Duplicate assessment revision')
    return max(visible,key=lambda entry:entry[:2])[2] if visible else None


def decimal_value(text):
    if text is None:
        return None
    if not isinstance(text,str) or not re.fullmatch(r'[+-]?[0-9]+(?:\.[0-9]+)?',text):
        raise ValueError('Expected normalized decimal string')
    return Decimal(text)
