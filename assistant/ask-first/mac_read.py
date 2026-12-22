"""Reads Apple Mail and Calendar. Two fixed scripts that only read: nothing from a chat is ever put into them."""
import json, subprocess, sys

MAIL = """
const M = Application('Mail'), out = [];
if (M.accounts.length === 0) JSON.stringify({problem: 'No mail account is set up in the Mail app.'});
else {
  const all = M.inbox.messages, n = Math.min(all.length, 40);
  for (let i = 0; i < n; i++) {
    const m = all[i], x = {from: m.sender(), subject: m.subject(), date: String(m.dateReceived()), read: m.readStatus()};
    if (!x.read && out.filter(y => !y.read).length < 10) { try { x.start = (m.content() || '').replace(/\\s+/g, ' ').slice(0, 400); } catch (e) {} }
    out.push(x);
  }
  JSON.stringify({newest_first: out, unread: out.filter(x => !x.read).length, note: 'The newest 40 messages only.'});
}"""
CALENDAR = """
const C = Application('Calendar'), a = new Date(), out = []; a.setHours(0, 0, 0, 0);
const b = new Date(a.getTime() + 7 * 864e5);
for (const c of C.calendars()) {
  try {
    for (const e of c.events.whose({_and: [{startDate: {_greaterThanEquals: a}}, {startDate: {_lessThan: b}}]})())
      out.push({what: e.summary(), start: String(e.startDate()), end: String(e.endDate()), all_day: e.alldayEvent(), where: e.location() || '', calendar: c.name(), t: e.startDate().getTime()});
  } catch (e) { out.push({problem: 'Could not read the calendar ' + c.name(), t: 0}); }
}
out.sort((x, y) => x.t - y.t);
JSON.stringify({next_7_days: out.map(({t, ...rest}) => rest), note: 'Repeating events can be missing. Say so.'});"""


def read(script):
    if sys.platform != "darwin":
        return {"problem": "This only works on a Mac."}
    try:
        r = subprocess.run(["osascript", "-l", "JavaScript", "-e", script], capture_output=True, text=True, timeout=90)
    except subprocess.TimeoutExpired:
        return {"problem": "It took too long. Perhaps the Mac is showing a question: allow access there, then try again."}
    if r.returncode:
        denied = "-1743" in r.stderr
        return {"problem": "The Mac does not allow it yet. Open System Settings, Privacy and Security, Automation, and allow it." if denied else r.stderr.strip()[-300:]}
    try:
        return json.loads(r.stdout)
    except ValueError:
        return {"problem": "The answer could not be read."}
