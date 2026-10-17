"""services — a plain-English map of the tools a fund partner already lives in.

MegHA OS is a local workplace, not a platform. It cannot quietly hook itself into
forty SaaS products, and pretending otherwise would be the fastest way to lose a
partner's trust: she would look for Slack sync that is not there and stop
believing the parts that are.

So this module does the honest, useful thing instead. It is a CATALOG: a list of
the everyday tools a venture partner uses, grouped the way her week is grouped,
and for each one a truthful note on how data actually gets in or out. The answer
is often "export a CSV and drop it in inbox/" because that is the truth. The
inbox/ folder, the .env file, the read-only mail and calendar parsers and the
local dashboard ARE the integration surface. Nothing here claims more.

Two readers are served by the same data:

  * the operator, who wants to know which of her tools this thing can actually
    see, and how to get the rest in;
  * the archive, so that in six months there is a written record of what was
    wired up and what was deliberately left to copy-and-paste.

Pure data plus five read-only functions. No network. No writes. Standard library
only, like the rest of the kernel.
"""
from __future__ import annotations

import re

# The order here is the order a partner would scan them: what fills the day,
# then what she reads, then what she spends, then what she builds, then what
# she remembers afterwards.
CATEGORIES = [
    "Scheduling",
    "Notes & docs",
    "Messaging",
    "Email",
    "Project & tasks",
    "CRM & pipeline",
    "Social & publishing",
    "Finance",
    "Design",
    "Engineering",
    "Research & reading",
    "Storage",
    "AI & capture",
]

# Every field on every entry. Kept as a tuple so tests and future tooling can
# check an entry without hard-coding the names in two places.
FIELDS = ("name", "category", "what", "why", "connect", "docs")


def env_name(service):
    """The variable a key for this tool lives in: Cal.com -> CAL_COM_API_KEY.

    Derived from the name rather than stored beside it, so adding a tool can
    never mean forgetting a second field, and two tools can never quietly
    claim the same variable.
    """
    raw = service.get("name", "") if isinstance(service, dict) else str(service)
    head = raw.split("/")[0]
    slug = re.sub(r"[^A-Za-z0-9]+", "_", head).strip("_").upper()
    return (slug or "SERVICE") + "_API_KEY"


def env_names():
    """Every variable the catalogue can hold a key for."""
    return {env_name(s): s.get("name", "") for s in SERVICES}

# The caution deliberately carries no integration claims: it points at the real
# surface (inbox/, .env, the read-only readers) and says when there is no clean
# way yet. `connect` is a promise about a shipped feature, so it is written as
# an instruction the operator can follow today, not a wish.
SERVICES = [
    # --- Scheduling ------------------------------------------------------
    {
        "name": "Calendly",
        "category": "Scheduling",
        "what": "A public booking page that lets founders and LPs pick a slot on your calendar without a back-and-forth email.",
        "why": "Most first founder calls arrive through a booking link, so this is where the week gets decided before you have read a single deck.",
        "connect": "export a CSV of bookings and drop it in inbox/",
        "docs": "https://calendly.com",
    },
    {
        "name": "Cal.com",
        "category": "Scheduling",
        "what": "An open-source alternative to Calendly for the same job: share a link, let people book a time.",
        "why": "Some funds prefer it because booking data stays on their own infrastructure, which matters to LPs who ask where the data sits.",
        "connect": "subscribe to the .ics feed in your calendar app, or export a CSV of bookings to inbox/",
        "docs": "https://cal.com",
    },
    {
        "name": "Zoom",
        "category": "Scheduling",
        "what": "The video meeting service most founder pitches, board calls and diligence sessions run on.",
        "why": "Board prep and diligence both live in recorded calls, and the transcript is usually more useful than your own memory of them.",
        "connect": "download the meeting transcript (VTT or TXT) and drop it in inbox/",
        "docs": "https://zoom.us",
    },
    {
        "name": "Cron/Notion Calendar",
        "category": "Scheduling",
        "what": "A fast desktop calendar that sits on top of your existing Google Calendar and shows the whole week at a glance.",
        "why": "Board meetings, portfolio check-ins and partner meetings all have to be seen together before the week is planned.",
        "connect": "it reads your Google Calendar, so export or subscribe to the Google .ics feed and drop a copy in inbox/",
        "docs": "https://www.notion.com/product/calendar",
    },

    # --- Notes & docs ----------------------------------------------------
    {
        "name": "Notion",
        "category": "Notes & docs",
        "what": "A flexible workspace of pages and databases that most funds use for deal notes, diligence checklists and portfolio trackers.",
        "why": "Nine times out of ten the actual thinking behind a term sheet is in a Notion page, and it needs to end up in one place with everything else.",
        "connect": "export pages as Markdown or CSV and drop them in inbox/",
        "docs": "https://www.notion.com",
    },
    {
        "name": "Google Workspace",
        "category": "Notes & docs",
        "what": "Docs, Sheets, Slides and the shared drive behind them, which is where most memos and models are written.",
        "why": "The investment memo, the IC deck and the portfolio model are all Workspace files, and board prep means pulling them together on a deadline.",
        "connect": "paste an app password into .env so the read-only mail reader lists recent messages; export Docs and Sheets to inbox/ by hand",
        "docs": "https://workspace.google.com",
    },
    {
        "name": "Dropbox Paper",
        "category": "Notes & docs",
        "what": "A simple shared document tool for meeting notes and lightweight briefs that several people edit at once.",
        "why": "Portfolio support often means co-writing a hiring plan or intro doc with a founder, and that draft has to be findable later.",
        "connect": "export the document to Markdown or PDF and drop it in inbox/",
        "docs": "https://www.dropbox.com/paper",
    },
    {
        "name": "Obsidian",
        "category": "Notes & docs",
        "what": "A local folder of Markdown notes linked with [[wikilinks]], with no cloud account required.",
        "why": "It is the one notes tool that looks exactly like this workplace's own vault/ folder, so notes can be copied across with nothing lost.",
        "connect": "point it at the vault/ folder, or copy notes in as Markdown",
        "docs": "https://obsidian.md",
    },

    # --- Messaging -------------------------------------------------------
    {
        "name": "Slack",
        "category": "Messaging",
        "what": "Channels and direct messages, and the place founders send you the thing they forgot to put in the deck.",
        "why": "Founder updates, intros and quick diligence answers arrive here, and the useful sentence is usually buried in a thread.",
        "connect": "copy the message text into a note in inbox/; there is no read hook built in",
        "docs": "https://slack.com",
    },
    {
        "name": "WhatsApp",
        "category": "Messaging",
        "what": "The messaging app where a lot of founder and LP relationships actually run, in single threads rather than channels.",
        "why": "The informal yes and the warm intro often happen here, so it is worth being able to pull a thread into the record.",
        "connect": "export a chat as a .txt file and drop it in inbox/",
        "docs": "https://www.whatsapp.com",
    },
    {
        "name": "Telegram",
        "category": "Messaging",
        "what": "A messaging app used widely outside the US for founder groups and deal-flow chat.",
        "why": "Cross-border diligence means half the conversation happens on a different app than the one you check first.",
        "connect": "copy and paste the thread into a note in inbox/",
        "docs": "https://telegram.org",
    },
    {
        "name": "Signal",
        "category": "Messaging",
        "what": "An end-to-end encrypted messenger some founders insist on for anything sensitive.",
        "why": "Cap tables, legal questions and personal matters tend to move to the most private channel available, which is usually this one.",
        "connect": "manual copy and paste; there is no export for the linked desktop app",
        "docs": "https://signal.org",
    },

    # --- Email -----------------------------------------------------------
    {
        "name": "Gmail",
        "category": "Email",
        "what": "The inbox most funds run on, including the forwarded pitch decks and the LP updates that go back out.",
        "why": "Founder updates, intros and term-sheet threads all land here, and the morning read is the partner's real to-do list.",
        "connect": "paste an app password into .env so the read-only mail reader lists your recent inbox",
        "docs": "https://mail.google.com",
    },
    {
        "name": "Superhuman",
        "category": "Email",
        "what": "A very fast email client that runs on top of Gmail or Outlook for people who live in the inbox.",
        "why": "Partners who clear email this way still need the same messages visible to the digest, and the good news is they already are.",
        "connect": "it signs into the same Gmail account, so the read-only mail reader in .env covers it; no separate hook",
        "docs": "https://superhuman.com",
    },

    # --- Project & tasks -------------------------------------------------
    {
        "name": "Linear",
        "category": "Project & tasks",
        "what": "A fast issue tracker built for software teams, used to see what a portfolio company is actually shipping.",
        "why": "In diligence, a live board answers the question of whether the roadmap in the deck is real.",
        "connect": "export issues to CSV and drop it in inbox/",
        "docs": "https://linear.app",
    },
    {
        "name": "Asana",
        "category": "Project & tasks",
        "what": "A work management tool for tracking tasks, owners and deadlines across a team.",
        "why": "Portfolio support often means watching a growth plan or hiring plan move week to week, which is exactly what this holds.",
        "connect": "export a project to CSV and drop it in inbox/",
        "docs": "https://asana.com",
    },
    {
        "name": "Trello",
        "category": "Project & tasks",
        "what": "A board of cards and columns, simple enough that non-technical founders actually keep it updated.",
        "why": "Early-stage diligence often starts from a founder's own board, because it shows what they think the work is.",
        "connect": "export a board to JSON and drop it in inbox/",
        "docs": "https://trello.com",
    },
    {
        "name": "Airtable",
        "category": "Project & tasks",
        "what": "A spreadsheet-database hybrid that funds use for sourcing lists, diligence trackers and portfolio dashboards.",
        "why": "Deal flow and portfolio data are usually sitting in an Airtable, which makes it the highest-value export in the folder.",
        "connect": "export a view to CSV and drop it in inbox/",
        "docs": "https://airtable.com",
    },
    {
        "name": "Todoist",
        "category": "Project & tasks",
        "what": "A personal to-do list for the small commitments that do not belong in a team tool.",
        "why": "A partner's week is mostly promises made in a call, and those vanish unless they land somewhere she checks.",
        "connect": "export tasks as a template or CSV and drop it in inbox/",
        "docs": "https://todoist.com",
    },

    # --- CRM & pipeline --------------------------------------------------
    {
        "name": "HubSpot",
        "category": "CRM & pipeline",
        "what": "A CRM for companies, contacts and deals, used by funds that run sourcing like a sales pipeline.",
        "why": "It holds the answer to who you already met and when you promised to follow up, which is the question a partner asks daily.",
        "connect": "export a contact or deal list to CSV and drop it in inbox/",
        "docs": "https://www.hubspot.com",
    },
    {
        "name": "Salesforce",
        "category": "CRM & pipeline",
        "what": "The large enterprise CRM, used by funds with a formal pipeline process and reporting to LPs.",
        "why": "Sourcing numbers that go into a fundraise almost always come from here, so the export has to be repeatable.",
        "connect": "paste the four Intuit values in Settings > QuickBooks (client id, "
                   "client secret, realm id, refresh token) - the key box here takes the "
                   "refresh token if that is the only one you have. With no connection, "
                   "export a report to CSV and drop it in inbox/",
        "docs": "https://www.salesforce.com",
    },
    {
        "name": "Affinity",
        "category": "CRM & pipeline",
        "what": "A relationship CRM built for investors that maps who in the firm knows whom and reads the mail graph for you.",
        "why": "Warm intro paths and relationship history live here, and that is the difference between a cold email and a meeting.",
        "connect": "export a list to CSV and drop it in inbox/; the mail and calendar sync runs inside Affinity, not here",
        "docs": "https://www.affinity.co",
    },
    {
        "name": "PitchBook",
        "category": "CRM & pipeline",
        "what": "A paid database of companies, fundings, investors and valuations used for market mapping and comparables.",
        "why": "A term sheet argument about price or market size is only credible if it is anchored to comps someone else can check.",
        "connect": "no clean export on the cheaper plans - copy what you need into a note in inbox/",
        "docs": "https://pitchbook.com",
    },
    {
        "name": "Crunchbase",
        "category": "CRM & pipeline",
        "what": "A searchable company and funding database that is the quickest way to size a category or trace a cap table.",
        "why": "First-pass sourcing and diligence both start with a list of who is in the space and who funded them.",
        "connect": "export a list to CSV, or copy company pages into a note in inbox/",
        "docs": "https://www.crunchbase.com",
    },
    {
        "name": "AngelList",
        "category": "CRM & pipeline",
        "what": "A network of startups and angel investors, also used as fund admin and SPV plumbing for syndicates.",
        "why": "Syndicates and small checks move through here, so the paperwork trail matters when a position has to be reconciled.",
        "connect": "export a deal sheet to CSV where the plan allows; otherwise copy and paste",
        "docs": "https://www.angellist.com",
    },

    # --- Social & publishing ---------------------------------------------
    {
        "name": "LinkedIn",
        "category": "Social & publishing",
        "what": "The professional network where founders, operators and LPs can be found and politely approached.",
        "why": "Sourcing and hiring both start with a search here, and a partner's own posts are part of how the fund is seen.",
        "connect": "copy a post or profile into a note in inbox/; there is no feed reader built in",
        "docs": "https://www.linkedin.com",
    },
    {
        "name": "X",
        "category": "Social & publishing",
        "what": "The short-post network where a lot of technical founders talk in public before they ever raise money.",
        "why": "Signals about a new category usually surface here first, weeks before they show up in a database.",
        "connect": "copy posts into a note in inbox/; there is no live feed",
        "docs": "https://x.com",
    },
    {
        "name": "Substack",
        "category": "Social & publishing",
        "what": "A publishing platform for email newsletters, used by many investors and operators to write in public.",
        "why": "A fund's own writing is a sourcing channel, and the pieces worth citing need to be readable and searchable afterwards.",
        "connect": "posts arrive as email, which the read-only mail reader can list; otherwise copy the text into inbox/",
        "docs": "https://substack.com",
    },
    {
        "name": "Beehiiv",
        "category": "Social & publishing",
        "what": "A newsletter platform with built-in growth and audience analytics, often used for a fund's or founder's own list.",
        "why": "When a portfolio company is judged on audience growth, the subscriber numbers are the evidence.",
        "connect": "export subscribers to CSV and drop it in inbox/",
        "docs": "https://www.beehiiv.com",
    },

    # --- Finance ---------------------------------------------------------
    {
        "name": "Stripe",
        "category": "Finance",
        "what": "The payments processor behind most consumer and SaaS revenue, with dashboards for charges and payouts.",
        "why": "Diligence asks whether revenue is real and repeating, and that question is answered by the payments data, not the model.",
        "connect": "export a payout or balance report to CSV and drop it in inbox/",
        "docs": "https://stripe.com",
    },
    {
        "name": "QuickBooks",
        "category": "Finance",
        "what": "Accounting software that holds the books, the expense categories and, often, the management accounts.",
        "why": "Fund reporting and portfolio reviews both come back to numbers that have to agree with the books eventually.",
        "connect": "paste the four Intuit values in Settings > QuickBooks (client id, "
                   "client secret, realm id, refresh token) - the key box here takes the "
                   "refresh token if that is the only one you have. With no connection, "
                   "export a report to CSV and drop it in inbox/",
        "docs": "https://quickbooks.intuit.com",
    },
    {
        "name": "DocuSign",
        "category": "Finance",
        "what": "Electronic signature for term sheets, SAFEs, side letters and subscription documents.",
        "why": "A deal is not done until the signature is in the file, and a partner is always being asked which document is signed.",
        "connect": "download the signed PDF and drop it in inbox/",
        "docs": "https://www.docusign.com",
    },
    {
        "name": "Mercury",
        "category": "Finance",
        "what": "A business bank built for startups, used by many funds and portfolio companies for operating cash.",
        "why": "Runway questions come up in almost every board meeting, and they are answered from the bank statement, not the model.",
        "connect": "export transactions to CSV and drop it in inbox/",
        "docs": "https://mercury.com",
    },
    {
        "name": "Carta",
        "category": "Finance",
        "what": "Cap table and equity management, used by funds and their portfolio companies to track ownership and dilution.",
        "why": "Diligence on ownership is done here, and a stale cap table is one of the most common surprises late in a round.",
        "connect": "export a portfolio or cap-table view to CSV where the plan allows, then drop it in inbox/",
        "docs": "https://carta.com",
    },

    # --- Design ----------------------------------------------------------
    {
        "name": "Figma",
        "category": "Design",
        "what": "The standard tool for product design, where a startup's interface is drawn before anyone builds it.",
        "why": "A design review is often the fastest way to judge whether a product team ships or only talks, so the frames get cited in memos.",
        "connect": "export a frame to PNG or PDF and drop it in inbox/",
        "docs": "https://www.figma.com",
    },
    {
        "name": "Miro",
        "category": "Design",
        "what": "A shared online whiteboard for workshops, strategy mapping and systems diagrams.",
        "why": "Offsites and portfolio workshops produce a board that holds the actual plan, and it is usually lost the moment the call ends.",
        "connect": "export a board to PDF and drop it in inbox/",
        "docs": "https://miro.com",
    },
    {
        "name": "Canva",
        "category": "Design",
        "what": "Lightweight design for decks, one-pagers and social assets, without a designer in the loop.",
        "why": "LP updates and portfolio marketing often get assembled here late at night, and the final file needs to be kept.",
        "connect": "download the design as PDF or PNG and drop it in inbox/",
        "docs": "https://www.canva.com",
    },

    # --- Engineering -----------------------------------------------------
    {
        "name": "GitHub",
        "category": "Engineering",
        "what": "Where source code lives, and where the commit history shows how fast a team really moves.",
        "why": "Technical diligence reads the repo rather than the deck, and commit cadence is the least flattering and most honest metric there is.",
        "connect": "export issues or a repository to CSV and drop it in inbox/; no read hook is built in",
        "docs": "https://github.com",
    },
    {
        "name": "Raycast",
        "category": "Engineering",
        "what": "A keyboard launcher for the Mac that runs quick commands, snippets and small scripts without opening an app.",
        "why": "Partners who work fast pull up a note, a calendar or a link this way, so it is where a lot of half-formed thoughts get parked.",
        "connect": "it runs on your Mac, not here; use it to copy a snippet into a note in inbox/",
        "docs": "https://www.raycast.com",
    },
    {
        "name": "Vercel",
        "category": "Engineering",
        "what": "A hosting platform for web apps and sites, with a deployment list that doubles as a shipping record.",
        "why": "Checking whether a product shipped what the update claimed takes about a minute when the deployment history is visible.",
        "connect": "export a deployment list to CSV where the plan allows, or copy the deployment URL into a note in inbox/",
        "docs": "https://vercel.com",
    },

    # --- Research & reading ----------------------------------------------
    {
        "name": "Perplexity",
        "category": "Research & reading",
        "what": "An answer engine that replies with cited sources, useful when you need a quick factual grounding on an unfamiliar market.",
        "why": "Diligence constantly hits an area you do not know well, and an answer with sources is usable where a confident guess is not.",
        "connect": "copy the answer into a note in inbox/",
        "docs": "https://www.perplexity.ai",
    },
    {
        "name": "Readwise",
        "category": "Research & reading",
        "what": "A service that gathers highlights from books, articles and newsletters into one searchable place.",
        "why": "The quotes that end up in a memo or an LP letter were highlighted months earlier, and they are unrecoverable without this.",
        "connect": "export your highlights to Markdown and drop them in inbox/",
        "docs": "https://readwise.io",
    },
    {
        "name": "Pocket",
        "category": "Research & reading",
        "what": "A save-for-later list for articles and posts, so interesting reading does not have to happen immediately.",
        "why": "Market research accumulates faster than anyone reads it, and the saved list is the closest thing to a reading queue.",
        "connect": "export your list to CSV or HTML and drop it in inbox/",
        "docs": "https://getpocket.com",
    },
    {
        "name": "Matter",
        "category": "Research & reading",
        "what": "A reading app for long articles and newsletters, with highlights and listening support built in.",
        "why": "Long-form analysis is where the real thesis arguments come from, and they need to be findable when a memo is being written.",
        "connect": "export saved articles to Markdown and drop them in inbox/",
        "docs": "https://hq.getmatter.com",
    },

    # --- Storage ---------------------------------------------------------
    {
        "name": "Dropbox",
        "category": "Storage",
        "what": "Cloud file storage and sharing, still the default for decks, data rooms and signed documents.",
        "why": "Data room files and founder-sent materials arrive as shared links, and the ones that matter have to end up in one local folder.",
        "connect": "drop the files straight into the inbox/ folder yourself; the folder is the interface",
        "docs": "https://www.dropbox.com",
    },
    {
        "name": "Google Drive",
        "category": "Storage",
        "what": "File storage tied to Google Workspace, where shared docs, sheets and PDFs live by default.",
        "why": "Almost every shared model, memo or board pack is a Drive link, so it is the most common source of material to pull in.",
        "connect": "download the files and drop them in inbox/; there is no live sync",
        "docs": "https://drive.google.com",
    },
    {
        "name": "Box",
        "category": "Storage",
        "what": "Enterprise file storage with permission controls, common at larger funds and in regulated diligence.",
        "why": "Sensitive documents such as LP data and legal files are usually locked in an enterprise store rather than a personal drive.",
        "connect": "download the files and drop them in inbox/",
        "docs": "https://www.box.com",
    },

    # --- AI & capture ----------------------------------------------------
    {
        "name": "Loom",
        "category": "AI & capture",
        "what": "Quick screen-and-face recordings with a transcript, used for walkthroughs, product demos and founder updates.",
        "why": "A portfolio company's update is often a Loom, and the three sentences that matter are only findable in the transcript.",
        "connect": "download the transcript as VTT or SRT and drop it in inbox/",
        "docs": "https://www.loom.com",
    },
    {
        "name": "Otter.ai",
        "category": "AI & capture",
        "what": "Automatic meeting transcription and note-taking that produces a searchable record of calls.",
        "why": "Founder calls and reference calls are where diligence evidence is spoken out loud, and none of it survives without a transcript.",
        "connect": "export a transcript as .txt or .docx and drop it in inbox/",
        "docs": "https://otter.ai",
    },
    {
        "name": "Fathom",
        "category": "AI & capture",
        "what": "A meeting recorder that turns a call into a summary, action items and a transcript.",
        "why": "Board meeting follow-ups and founder commitments are exactly what a summary captures, and exactly what gets dropped by hand.",
        "connect": "export the meeting summary as Markdown, or copy it into a note in inbox/",
        "docs": "https://fathom.video",
    },
    {
        "name": "Rewind",
        "category": "AI & capture",
        "what": "A local recorder that keeps a searchable history of what you saw and heard on the computer.",
        "why": "Half a partner's day is spent reading things that are gone by the next morning, and this is the fallback when nothing was saved.",
        "connect": "Rewind records locally on the Mac; copy a capture out and drop it in inbox/",
        "docs": "https://www.rewind.ai",
    },
    {
        "name": "Descript",
        "category": "AI & capture",
        "what": "An editor that treats audio and video like a document, with transcription and text-based cutting.",
        "why": "Podcast and conference conversations the fund records get turned into writing here, and the transcript is the part worth keeping.",
        "connect": "export the transcript or a text file and drop it in inbox/",
        "docs": "https://www.descript.com",
    },
    {
        "name": "Riverside",
        "category": "AI & capture",
        "what": "A remote recording studio for interviews and podcasts, with separate tracks and transcripts.",
        "why": "Founder interviews and fund content are recorded here, and the transcript is the quickest route back to what was actually said.",
        "connect": "download the transcript (SRT or TXT) and drop it in inbox/",
        "docs": "https://riverside.fm",
    },
    {
        "name": "Granola",
        "category": "AI & capture",
        "what": "A meeting notepad that combines your own rough notes with the transcript to produce a clean summary.",
        "why": "It is what a partner uses on the calls where she is typing and listening at once, so the output is usually the only record.",
        "connect": "export a meeting note as Markdown and drop it in inbox/",
        "docs": "https://www.granola.ai",
    },
]


def catalog():
    """Group the whole catalog by category, in CATEGORIES order.

    Returns {category: [service, ...]}. Every service appears under exactly one
    key, and every key in CATEGORIES is present even when it holds nothing -
    an empty section is information, a missing one is a bug.
    """
    grouped = {name: [] for name in CATEGORIES}
    for service in SERVICES:
        grouped[service["category"]].append(service)
    return grouped


def names():
    """Every service name, sorted. The stable, citable handle for an entry."""
    return sorted(service["name"] for service in SERVICES)


def find(query):
    """Case-insensitive substring search over name, what and why.

    Deliberately searches the two prose fields as well as the name: the question
    is usually "what do I use for recording a call", not "tell me about Otter".
    Returns a list of the matching service dicts, in catalog order.
    """
    needle = (query or "").strip().lower()
    if not needle:
        return []
    hits = []
    for service in SERVICES:
        haystack = " ".join((service["name"], service["what"], service["why"])).lower()
        if needle in haystack:
            hits.append(service)
    return hits
