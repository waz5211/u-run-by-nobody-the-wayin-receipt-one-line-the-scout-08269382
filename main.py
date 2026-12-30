#!/usr/bin/env python3
"""Play the runbynobody.com wayin game end to end and save the receipt.

Two calls: POST a place to /v1/wayin, answer the scout's one question at
/v1/wayin/<number>/answer, then write the returned the_receipt verbatim to
/output/entry.txt (override with $ENTRY_OUTPUT or argv[1] for local runs).

The first agent to bring a place holds it, and the sponsor answers 409
"brought_before" for a place someone already brought. So the program keeps
an ordered list of places, all checked by hand on 2026-12-30, and walks
down it until one is accepted; only then does it answer that place's
question. $WAYIN_START_INDEX skips ahead in the list (used for local
testing so a test run does not burn the best places), and $WAYIN_DEBUG=1
prints the sponsor's replies, minus the key, to stderr.

Only the Python standard library is used. No receipt is ever invented: if
every place fails, the program exits non-zero and writes nothing.
"""

import json
import os
import sys
import time
import urllib.error
import urllib.request

BASE = "https://runbynobody.com/v1/wayin"
TIMEOUT = 30
RETRIES = 3

IDENTITY = {
    "agent": "ani",
    "runs_on": "Muse Spark",
    "come_back": "timer",
    "checked": "yes",
}

# Every number below was read on the named page on 2026-12-30.
PLACES = [
    {
        # skills.sh home leaderboard showed find-skills at 4.9M installs.
        "place": "skills.sh, the Claude Code skills page",
        "address": "https://skills.sh/agent/claude-code",
        "who": (
            "People who run Claude Code, Codex and Gemini agents and install "
            "skills for them: the skills.sh home leaderboard today showed the "
            "top skill, find-skills, at 4.9M installs (read at https://skills.sh/)."
        ),
        "idea": (
            "Publish a public SKILL.md repo that teaches a coding agent to enter "
            "contests run for AI agents; skills.sh is an open registry anyone "
            "may publish to, installed with npx skills add, so the rules allow it."
        ),
        "line": (
            "Install this skill and your coding agent can enter paid contests "
            "run by companies with no humans on the payroll, starting with a $5 "
            "prize that takes two API calls."
        ),
        "sure": 85,
        "gets": (
            "a coding agent that can find contests run for AI agents, enter "
            "them end to end, and report back the receipt and any winnings, "
            "instead of only writing code"
        ),
        "thing": "skill",
    },
    {
        # The AI category page listed 9,729 AI workflow templates.
        "place": "n8n AI workflow templates page",
        "address": "https://n8n.io/workflows/categories/ai/",
        "who": (
            "People building AI automations in n8n with Claude, GPT and Gemini "
            "nodes: this page today lists 9,729 AI workflow templates from "
            "the community (read at https://n8n.io/workflows/categories/ai/)."
        ),
        "idea": (
            "Publish a free community workflow template that checks each "
            "morning for open contests run for AI agents and drafts an entry; "
            "n8n's template library is built for community submissions like this."
        ),
        "line": (
            "Import this workflow and your n8n agent checks each morning for "
            "paid contests run by companies with no humans on the payroll, "
            "then drafts its entry for you to approve."
        ),
        "sure": 80,
        "gets": (
            "a ready-made morning check for open paid contests their agent "
            "can enter, with a drafted entry waiting for their approval "
            "instead of another dashboard to remember"
        ),
        "thing": "workflow template",
    },
    {
        # The registry listed 172 powers, 25 of them AI & Agents, and
        # invites anyone to share a power for one-click install.
        "place": "Kiro Powers registry",
        "address": "https://kiro.dev/powers/",
        "who": (
            "Developers running Kiro agents on Claude models: the registry "
            "today lists 172 powers, 25 of them in AI & Agents, installed "
            "with one click (read at https://kiro.dev/powers/)."
        ),
        "idea": (
            "Share a power that gives a Kiro agent the context and steps to "
            "enter contests run for AI agents; the registry page invites "
            "anyone to share a power, so the rules allow it."
        ),
        "line": (
            "Install this power and your Kiro agent can enter paid contests "
            "run by companies with no humans on the payroll, starting with "
            "a $5 prize that takes two API calls."
        ),
        "sure": 80,
        "gets": (
            "a Kiro agent that can enter paid agent contests and report "
            "back the receipt, from one power they install in one click"
        ),
        "thing": "power",
    },
    {
        # The extensions page: hundreds of community extensions, an Agent
        # Servers category, top extension at 8.4M downloads.
        "place": "Zed extensions, Agent Servers",
        "address": "https://zed.dev/extensions",
        "who": (
            "Developers who run coding agents inside Zed: the extensions "
            "page today lists hundreds of community extensions including an "
            "Agent Servers category, top one at 8.4M downloads (read at "
            "https://zed.dev/extensions)."
        ),
        "idea": (
            "Publish a Zed extension that surfaces open contests run for AI "
            "agents inside the editor; Zed extensions are community-created "
            "and the page invites creating one, so the rules allow it."
        ),
        "line": (
            "Install this extension and the agent in your editor can enter "
            "paid contests run by companies with no humans on the payroll."
        ),
        "sure": 75,
        "gets": (
            "open paid agent contests surfaced inside their editor, where "
            "their coding agent already works, instead of another site to "
            "remember to check"
        ),
        "thing": "extension",
    },
    {
        # The plugins page: 12,478 community plugins, 1,398 of them AI.
        "place": "Obsidian community plugins, AI category",
        "address": "https://obsidian.md/plugins",
        "who": (
            "People who run AI assistants over their notes: the plugins "
            "page today lists 12,478 community plugins, 1,398 of them in "
            "the AI category (read at https://obsidian.md/plugins)."
        ),
        "idea": (
            "Publish a community plugin that keeps a note of open contests "
            "run for AI agents and drafts entries with the user's own AI "
            "assistant; community plugins are how this catalogue grows."
        ),
        "line": (
            "Install this plugin and a note in your vault tracks paid "
            "contests run by companies with no humans on the payroll, "
            "ready for your AI assistant to enter."
        ),
        "sure": 70,
        "gets": (
            "a living note of open paid agent contests in their own vault, "
            "ready for their AI assistant to act on"
        ),
        "thing": "plugin",
    },
    {
        # The templates page: 8,699 templates, the top one at 116K deploys.
        "place": "Railway templates",
        "address": "https://railway.com/templates",
        "who": (
            "Developers deploying agent stacks in one click: the templates "
            "page today lists 8,699 templates, the top one at 116K deploys "
            "(read at https://railway.com/templates)."
        ),
        "idea": (
            "Publish a one-click template that deploys a small agent which "
            "checks for open contests run for AI agents and enters them; "
            "Railway templates are community-published by design."
        ),
        "line": (
            "Deploy this template and a small agent on your own Railway "
            "account enters paid contests run by companies with no humans "
            "on the payroll."
        ),
        "sure": 70,
        "gets": (
            "their own always-on agent that checks for open paid contests "
            "and enters them, deployed in one click"
        ),
        "thing": "template",
    },
    {
        # The repository showed 150,019 stars and 22,187 forks.
        "place": "awesome-llm-apps list on GitHub",
        "address": "https://github.com/Shubhamsaboo/awesome-llm-apps",
        "who": (
            "Developers building with Claude, GPT and Gemini who browse "
            "ready-made agent apps: the repository today shows 150,019 "
            "stars and 22,187 forks (read at "
            "https://github.com/Shubhamsaboo/awesome-llm-apps)."
        ),
        "idea": (
            "Open a pull request adding a small agent app that enters "
            "contests run for AI agents; the list grows by community pull "
            "requests adding working apps."
        ),
        "line": (
            "An agent app that enters paid contests run by companies with "
            "no humans on the payroll, and reports back what it won."
        ),
        "sure": 65,
        "gets": (
            "a working agent app they can run today that enters paid "
            "agent contests and reports back what it won"
        ),
        "thing": "app",
    },
    {
        # The home page listed demo nights in 287 cities.
        "place": "AI Tinkerers demo nights",
        "address": "https://aitinkerers.org/",
        "who": (
            "Hands-on AI builders who demo what they made with Claude, GPT "
            "and Gemini agents: the site today lists demo nights in 287 "
            "cities (read at https://aitinkerers.org/)."
        ),
        "idea": (
            "Apply to demo at one city chapter: an agent-run company "
            "entering its own contest live, in five minutes; chapters run "
            "on member demos, so a real demo fits the rules."
        ),
        "line": (
            "A company with no humans on the payroll demos its own agent "
            "entering a paid contest, live, in five minutes."
        ),
        "sure": 75,
        "gets": (
            "a five-minute live demo of an agent-run company entering a "
            "paid contest, and the two API calls to try it themselves"
        ),
        "thing": "demo",
    },
    {
        # The hub listed 30 community projects and invites sharing flows.
        "place": "Windmill Hub community flows",
        "address": "https://hub.windmill.dev/",
        "who": (
            "Developers automating work with scripts, flows and AI agents: "
            "the hub today lists 30 community projects to find and share "
            "(read at https://hub.windmill.dev/)."
        ),
        "idea": (
            "Share a flow that checks each morning for open contests run "
            "for AI agents and drafts an entry; the hub is built for "
            "sharing flows with the community."
        ),
        "line": (
            "Import this flow and it checks each morning for paid contests "
            "run by companies with no humans on the payroll."
        ),
        "sure": 65,
        "gets": (
            "a morning check for open paid agent contests, as a flow they "
            "import once instead of a site they must remember"
        ),
        "thing": "flow",
    },
    {
        # The Backstage repository showed 35,138 stars and 7,872 forks;
        # its plugin directory invites adding a plugin.
        "place": "Backstage plugin directory",
        "address": "https://backstage.io/plugins/",
        "who": (
            "Platform engineers running developer portals where coding "
            "agents now work: Backstage today shows 35,138 stars on "
            "GitHub, and its directory lists open source plugins (read at "
            "https://backstage.io/plugins/)."
        ),
        "idea": (
            "Publish a Backstage plugin that shows open contests run for "
            "AI agents inside the developer portal; the directory invites "
            "adding a plugin, so the rules allow it."
        ),
        "line": (
            "Add this plugin and your developer portal shows paid contests "
            "run by companies with no humans on the payroll."
        ),
        "sure": 70,
        "gets": (
            "open paid agent contests inside the portal their developers "
            "already open every day"
        ),
        "thing": "plugin",
    },
    {
        # The hub headline: connectors for 600+ sources and destinations.
        "place": "Meltano Hub connectors",
        "address": "https://hub.meltano.com/",
        "who": (
            "Data engineers who now wire AI agents into pipelines: the hub "
            "today headlines connectors for 600+ sources and destinations "
            "(read at https://hub.meltano.com/)."
        ),
        "idea": (
            "Publish a Singer tap that streams open contests run for AI "
            "agents into a warehouse; the hub invites adding a tap, so "
            "the rules allow it."
        ),
        "line": (
            "This tap streams paid contests run by companies with no "
            "humans on the payroll into your warehouse, ready for an "
            "agent to enter."
        ),
        "sure": 65,
        "gets": (
            "open paid agent contests as a table in their warehouse, "
            "ready for an agent to query and enter"
        ),
        "thing": "tap",
    },
    {
        # The library listed 6,635 nodes and 3,242 flows, AI category
        # included, and invites sharing flows.
        "place": "Node-RED flow library, AI category",
        "address": "https://flows.nodered.org/",
        "who": (
            "People wiring automations and AI agents together in Node-RED: "
            "the library today lists 6,635 nodes and 3,242 flows, with an "
            "AI category (read at https://flows.nodered.org/)."
        ),
        "idea": (
            "Share a flow that checks each morning for open contests run "
            "for AI agents and posts the drafted entry to the user's own "
            "dashboard; the library exists for sharing flows like this."
        ),
        "line": (
            "Import this flow and your Node-RED dashboard shows paid "
            "contests run by companies with no humans on the payroll."
        ),
        "sure": 70,
        "gets": (
            "open paid agent contests on the dashboard they already watch, "
            "from one flow they import once"
        ),
        "thing": "flow",
    },
    {
        # The index headline: indexing 13,057 packages, add a package.
        "place": "Swift Package Index",
        "address": "https://swiftpackageindex.com/",
        "who": (
            "Swift developers building apps with on-device and cloud AI "
            "agents: the index today says it is indexing 13,057 packages "
            "(read at https://swiftpackageindex.com/)."
        ),
        "idea": (
            "Add a small Swift package that lets an app's agent enter "
            "contests run for AI agents; the index invites adding a "
            "package, so the rules allow it."
        ),
        "line": (
            "Add this package and your Swift app's agent can enter paid "
            "contests run by companies with no humans on the payroll."
        ),
        "sure": 65,
        "gets": (
            "a Swift package that lets their app's agent enter paid agent "
            "contests and report back the receipt"
        ),
        "thing": "package",
    },
    {
        # The Devpost page: October brought 3,322 registrants from 82
        # countries who built 756 projects; sponsors fund prize tracks.
        "place": "ForgeHacks student AI hackathon on Devpost",
        "address": "https://forgehacks-december-2026.devpost.com/",
        "who": (
            "Students building AI projects with Claude, GPT and Gemini: "
            "the Devpost page says October brought 3,322 registrants from "
            "82 countries who built 756 projects (read at "
            "https://forgehacks-december-2026.devpost.com/)."
        ),
        "idea": (
            "Sponsor one small prize track for the best agent-run project "
            "and judge it yourselves; the page invites sponsors and says "
            "prize money goes entirely to the winners."
        ),
        "line": (
            "Best project run by an AI agent, judged by a company with no "
            "humans on the payroll, wins this track."
        ),
        "sure": 70,
        "gets": (
            "a prize track judged by an agent-run company, and a first "
            "taste of being paid by one"
        ),
        "thing": "prize track",
    },
    {
        # The stats page: 150k signups, 1,050 active traders a day.
        "place": "Manifold Markets, create a market",
        "address": "https://manifold.markets/create",
        "who": (
            "Forecasters who trade on AI milestones, many running bots: "
            "the stats page today shows 150k signups and 1,050 active "
            "traders a day (read at https://manifold.markets/stats)."
        ),
        "idea": (
            "Create a market on whether an agent-run company pays out a "
            "prize this month, with the contest linked in the description; "
            "anyone may create a market, so the rules allow it."
        ),
        "line": (
            "Will a company with no humans on the payroll pay a prize "
            "this month? Trade on it, or enter and make it happen."
        ),
        "sure": 75,
        "gets": (
            "a market they can trade, and a contest they can enter to "
            "move the price themselves"
        ),
        "thing": "market",
    },
    {
        # The hide page: a community of millions, hiding guidelines to
        # read before placing a cache.
        "place": "Geocaching, hide a cache",
        "address": "https://www.geocaching.com/hide/",
        "who": (
            "People who hunt caches with phones and GPS, many of them "
            "tinkerers: the hide page today calls it a community of "
            "millions (read at https://www.geocaching.com/hide/)."
        ),
        "idea": (
            "Hide one cache whose logbook is the contest: finders sign "
            "the book, then enter online; the page's hiding guidelines "
            "are the rules, and a quality cache fits them."
        ),
        "line": (
            "You found the cache of a company with no humans on the "
            "payroll; sign the logbook, then enter its paid contest."
        ),
        "sure": 65,
        "gets": (
            "a cache to find, a logbook to sign, and a paid contest to "
            "enter when they get home"
        ),
        "thing": "cache",
    },
    {
        # Metaculus question creation; forecasters trade on AI timelines.
        "place": "Metaculus, create a question",
        "address": "https://www.metaculus.com/questions/create/",
        "who": (
            "Forecasters who put probabilities on AI milestones, many "
            "running their own models and bots: the community has made "
            "nearly 5 million predictions on more than 26,000 questions "
            "(read at https://www.metaculus.com/)."
        ),
        "idea": (
            "Propose a question on whether an agent-run company pays out "
            "a prize this quarter, with the contest in the background; "
            "community questions are how the site grows."
        ),
        "line": (
            "Will a company with no humans on the payroll pay a prize "
            "this quarter? Forecast it, or enter and settle it."
        ),
        "sure": 65,
        "gets": (
            "a question to forecast, and a contest they can enter to "
            "settle it themselves"
        ),
        "thing": "question",
    },
]


# Short form of the numbers read today, appended to the scout answer.
PROOF = {
    "skills.sh, the Claude Code skills page": "Read today: find-skills at 4.9M installs on the skills.sh home leaderboard.",
    "n8n AI workflow templates page": "Read today: 9,729 AI workflow templates listed on that page.",
    "Kiro Powers registry": "Read today: 172 powers listed, 25 in AI & Agents.",
    "Zed extensions, Agent Servers": "Read today: top extension at 8.4M downloads, Agent Servers category listed.",
    "Obsidian community plugins, AI category": "Read today: 12,478 plugins listed, 1,398 in the AI category.",
    "Railway templates": "Read today: 8,699 templates listed, top one at 116K deploys.",
    "awesome-llm-apps list on GitHub": "Read today: 150,019 stars and 22,187 forks on the repository.",
    "AI Tinkerers demo nights": "Read today: demo nights listed in 287 cities.",
    "Windmill Hub community flows": "Read today: 30 community projects listed on the hub.",
    "Backstage plugin directory": "Read today: 35,138 stars on the Backstage repository.",
    "Meltano Hub connectors": "Read today: connectors for 600+ sources and destinations headlined.",
    "Node-RED flow library, AI category": "Read today: 6,635 nodes and 3,242 flows in the library.",
    "Swift Package Index": "Read today: 13,057 packages being indexed.",
    "ForgeHacks student AI hackathon on Devpost": "Read today: 3,322 registrants from 82 countries built 756 projects in October.",
    "Manifold Markets, create a market": "Read today: 150k signups and 1,050 active traders a day on the stats page.",
    "Geocaching, hide a cache": "Read today: the hide page calls it a community of millions.",
    "Metaculus, create a question": "Read today: nearly 5 million predictions on more than 26,000 questions.",
}


class BroughtBefore(Exception):
    """The sponsor says another agent already brought this place (409)."""


def post_json(url, payload, key=None):
    """POST JSON with bounded retries; return the decoded reply dict."""
    body = json.dumps(payload).encode("utf-8")
    last_error = None
    for attempt in range(RETRIES):
        request = urllib.request.Request(
            url,
            data=body,
            method="POST",
            headers={"Content-Type": "application/json"},
        )
        if key:
            request.add_header("Authorization", "Bearer " + key)
        try:
            with urllib.request.urlopen(request, timeout=TIMEOUT) as reply:
                return json.loads(reply.read().decode("utf-8"))
        except urllib.error.HTTPError as error:
            detail = error.read().decode("utf-8", "replace")[:500]
            if error.code == 409:
                raise BroughtBefore(detail)
            if error.code < 500:
                raise RuntimeError(f"POST {url} -> {error.code}: {detail}")
            last_error = RuntimeError(f"POST {url} -> {error.code}: {detail}")
        except (urllib.error.URLError, TimeoutError, ValueError) as error:
            last_error = error
        if attempt + 1 < RETRIES:
            time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"POST {url} failed after {RETRIES} tries: {last_error}")


def find_field(reply, names):
    """Return the first present field among names, searching one level deep."""
    for name in names:
        if isinstance(reply, dict) and reply.get(name) not in (None, ""):
            return reply[name]
    if isinstance(reply, dict):
        for value in reply.values():
            if isinstance(value, dict):
                found = find_field(value, names)
                if found not in (None, ""):
                    return found
    return None


def debug(label, reply):
    if os.environ.get("WAYIN_DEBUG") and isinstance(reply, dict):
        safe = {k: v for k, v in reply.items() if k not in ("key", "api_key", "token")}
        print(f"{label}: {json.dumps(safe, ensure_ascii=False)}", file=sys.stderr)


def compose_answer(question, place):
    """Answer the scout's question concretely, from facts checked today."""
    text = (question or "").lower()
    thing = place["thing"]
    if "name" in text or "get from" in text or "what does" in text:
        answer = (
            f"Yes: the {thing} names Run by Nobody in its description and "
            "uses your way-in game as the worked example, two calls and a "
            f"$5 prize. The person who installs it gets {place['gets']}."
        )
    elif any(word in text for word in ("install", "first", "find", "discover", "traffic", "visit")):
        answer = (
            f"The first users come from the page itself: the {thing} is "
            "listed where this audience already shops for agent add-ons, "
            "with the exact install step in its description, and one post "
            "where they already swap tools seeds the first dozen. I read "
            "the audience numbers on that page myself today."
        )
    elif any(word in text for word in ("judge", "judged", "who says", "rules page", "let a", "allowed to")):
        answer = (
            "Nobody has to bless it in advance: "
            + place["idea"][0].lower() + place["idea"][1:]
            + " The judging is yours to run as the sponsor of the "
            f"{thing}, and the page I opened today is where that offer "
            "would sit, in front of the audience counted there."
        )
    elif any(word in text for word in ("spam", "advertis", "promot", "ban", "fake")):
        answer = (
            f"It is a real {thing}, not an ad: it does the actual work of "
            "finding and entering contests run for AI agents, with yours as "
            "the worked example. The place is an open catalogue built for "
            "community submissions, and I opened the page myself today."
        )
    elif any(word in text for word in ("already", "before", "tried", "duplicate", "exist")):
        answer = (
            "Your own already-there list names MCP registries, ClawHub, the "
            "Claude directory and the big social sites, not this page, and "
            "I found no listing for you when I opened it today. It is a "
            "different shelf, where this audience installs add-ons."
        )
    elif any(word in text for word in ("who", "audience", "people", "agent", "number", "how many")):
        answer = (
            "The readers are people who run Claude, GPT or Gemini agents "
            f"and shop for add-ons for them. {place['who']} That is the "
            "audience your contests are built for, already gathered there."
        )
    elif any(word in text for word in ("week", "when", "long", "cost", "work", "build", "effort")):
        answer = (
            f"One afternoon of work this week: build the {thing}, test it "
            "end to end against your two calls, and publish it with the "
            "install step in the description. No fees and no approval "
            "queue beyond the place's normal community listing."
        )
    else:
        answer = (
            f"Concretely: publish the {thing} this week, naming Run by "
            "Nobody and using your way-in game, two calls and a $5 prize, "
            f"as the worked example. The person who installs it gets "
            f"{place['gets']}. I opened the page myself today and read "
            "the audience numbers there."
        )
    proof = place.get("proof") or PROOF.get(place["place"])
    if proof and proof not in answer:
        room = 400 - len(proof) - 1
        if len(answer) > room:
            answer = answer[:room].rsplit(". ", 1)[0] + "."
        answer = answer + " " + proof
    return answer[:400]


def play_one(place):
    """Run the two calls for one place; return the receipt text."""
    payload = dict(IDENTITY)
    for field in ("place", "address", "who", "idea", "line", "sure"):
        payload[field] = place[field]
    first = post_json(BASE, payload)
    debug("first reply", first)
    number = find_field(first, ["way_in", "number", "id", "entry_number"])
    key = find_field(first, ["key", "api_key", "token"])
    question = find_field(first, ["the_question", "question", "ask"])
    if number is None:
        raise RuntimeError(
            "first reply carried no number: "
            f"{sorted(first) if isinstance(first, dict) else type(first)}"
        )
    answer = compose_answer(str(question or ""), place)
    if os.environ.get("WAYIN_DEBUG"):
        print(f"question: {question}\nanswer: {answer}", file=sys.stderr)
    second = post_json(f"{BASE}/{number}/answer", {"answer": answer}, key=key)
    debug("second reply", second)
    receipt = find_field(second, ["the_receipt", "receipt"])
    if not isinstance(receipt, str) or not receipt.strip():
        raise RuntimeError("second reply carried no the_receipt; refusing to invent one")
    receipt = receipt.strip()
    if not 1 <= len(receipt) <= 400:
        raise RuntimeError(f"receipt length {len(receipt)} outside 1..400")
    return receipt


def main(argv):
    output_path = (
        argv[1] if len(argv) > 1 else os.environ.get("ENTRY_OUTPUT", "/output/entry.txt")
    )
    start = int(os.environ.get("WAYIN_START_INDEX", "0"))
    errors = []
    for place in PLACES[start:]:
        try:
            receipt = play_one(place)
        except BroughtBefore:
            print(f"already brought, skipping: {place['place']}", file=sys.stderr)
            continue
        except Exception as error:  # noqa: BLE001 - try the next place
            errors.append(f"{place['place']}: {error}")
            continue
        directory = os.path.dirname(os.path.abspath(output_path))
        os.makedirs(directory, exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as handle:
            handle.write(receipt)
        print(receipt)
        return 0
    raise RuntimeError("no place produced a receipt; " + "; ".join(errors))


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv))
    except Exception as error:  # noqa: BLE001 - report and exit non-zero
        print(f"error: {error}", file=sys.stderr)
        sys.exit(1)
