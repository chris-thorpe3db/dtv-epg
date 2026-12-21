#!/usr/bin/env python3
"""Fetch DTV's public Cablecast schedule and produce an XMLTV guide."""
import argparse
import json
import os
import sys
import tempfile
import xml.etree.ElementTree as ET
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

API = 'https://cloud.cablecast.tv/api/publicsitedata/schedule'
CHANNEL = 'dtv.davison.mi.us'

def read_response(text):
    # Also accept a JSON response copied as a Markdown fenced block.
    text = text.strip().lstrip('\ufeff')
    if text.startswith('```'):
        text = text.split('\n', 1)[1].rsplit('```', 1)[0].strip()
    result = json.loads(text)
    if not isinstance(result, dict) or not isinstance(result.get('scheduleItems'), list):
        raise ValueError('Expected a JSON object with a scheduleItems array')
    return result['scheduleItems']

def fetch(day):
    url = API + '?' + urlencode({'currentDay': day.isoformat(), 'host': 'dtv.cablecast.tv', 'site': '1'})
    request = Request(url, headers={'Accept': 'application/json', 'User-Agent': 'DTV-XMLTV/1.0'})
    with urlopen(request, timeout=30) as response:
        return read_response(response.read().decode('utf-8-sig'))

def parse_time(value):
    if not isinstance(value, str):
        raise ValueError('Missing schedule timestamp')
    result = datetime.fromisoformat(value.replace('Z', '+00:00'))
    if result.tzinfo is None:
        raise ValueError('Schedule timestamp has no timezone: ' + value)
    return result.astimezone(timezone.utc)

def render(groups, channel_id):
    entries = {}
    for items in groups:
        for item in items:
            if str(item.get('channelId')) != '1' or item.get('deleted'):
                continue
            start, stop = parse_time(item.get('runDateTime')), parse_time(item.get('endDateTime'))
            if stop <= start:
                raise ValueError('Programme has invalid start/end: ' + str(item.get('scheduleItemId')))
            show = item.get('show') or {}
            title = item.get('title') or show.get('title') or 'Untitled'
            # Daily responses may include neighbouring days.
            key = (str(item.get('scheduleItemId')), start.isoformat())
            entries[key] = (start, stop, title, show)
    if not entries:
        raise ValueError('No channel 1 programmes returned; existing output was not replaced')
    tv = ET.Element('tv', {'generator-info-name': 'DTV Cablecast XMLTV'})
    channel = ET.SubElement(tv, 'channel', {'id': channel_id})
    ET.SubElement(channel, 'display-name').text = 'DTV Davison'
    fmt = lambda t: t.strftime('%Y%m%d%H%M%S +0000')
    def add_programme(start, stop, title, show=None):
        programme = ET.SubElement(tv, 'programme', {'start': fmt(start), 'stop': fmt(stop), 'channel': channel_id})
        ET.SubElement(programme, 'title', {'lang': 'en'}).text = title
        if show and show.get('thumbnailUrl'):
            ET.SubElement(programme, 'icon', {'src': show['thumbnailUrl']})

    cursor = None
    gaps = 0
    for start, stop, title, show in sorted(entries.values(), key=lambda x: (x[0], x[2])):
        if cursor is not None and start > cursor:
            add_programme(cursor, start, 'OFF-AIR')
            gaps += 1
        add_programme(start, stop, title, show)
        cursor = max(cursor, stop) if cursor else stop
    ET.indent(tv, space='  ')
    return ET.tostring(tv, encoding='utf-8', xml_declaration=True), len(entries), gaps

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', default='dtv-epg.xml', help='Output XMLTV file')
    parser.add_argument('--days', type=int, default=7, help='Consecutive dates to request (default 7)')
    parser.add_argument('--start-date', type=date.fromisoformat, default=None, help='First date, YYYY-MM-DD (default: local date)')
    parser.add_argument('--channel-id', default=CHANNEL, help='XMLTV channel ID; match your playlist tvg-id')
    parser.add_argument('--input', help='Use a saved JSON response instead of fetching the API')
    args = parser.parse_args()
    if not 1 <= args.days <= 31:
        parser.error('--days must be between 1 and 31')
    output = Path(args.output).expanduser().resolve()
    try:
        if args.input:
            groups = [read_response(Path(args.input).read_text(encoding='utf-8-sig'))]
        else:
            first = args.start_date or date.today()
            groups = [fetch(first + timedelta(days=i)) for i in range(args.days)]
        content, count, gaps = render(groups, args.channel_id)
        # Replace only after every fetch and the complete XML generation succeeds.
        fd, tmp = tempfile.mkstemp(prefix='.dtv-epg-', suffix='.tmp', dir=str(output.parent))
        try:
            with os.fdopen(fd, 'wb') as stream:
                stream.write(content)
            os.replace(tmp, output)
        finally:
            if os.path.exists(tmp):
                os.unlink(tmp)
        print(f'Wrote {count} scheduled programmes and {gaps} OFF-AIR entries to {output} (channel ID: {args.channel_id})')
    except Exception as exc:
        print(f'Error: {exc}', file=sys.stderr)
        return 1
    return 0

if __name__ == '__main__':
    sys.exit(main())
