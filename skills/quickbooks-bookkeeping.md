---
name: quickbooks-bookkeeping
description: Work the books when QuickBooks is connected - invoices, expenses, receipts and the tax pack. Use when the ask is to file receipts, close a month, summarise sales tax, or prepare anything QuickBooks would be asked to post.
triggers: [quickbooks, bookkeeping, receipts, expenses, invoices, sales tax, month end, close, filing]
---
# QuickBooks bookkeeping

Four credentials make this possible, all set in Settings > QuickBooks: client id,
client secret, realm (company) id, and a refresh token. If any is missing the lane
is closed and the honest answer says so - it does not guess at numbers.

## What this lane does

1. **Read first.** Pull invoices, expenses, payments and attachments for the period
   in question before writing a word about the books.
2. **Receipts are matched, not invented.** Every receipt is matched to a transaction
   by amount, date and vendor. A receipt that matches nothing is listed as unmatched
   with its date and amount; it is never quietly attributed to the nearest expense.
3. **The tax pack is a working paper.** Sales tax by jurisdiction and period, with the
   transactions behind each line, plus what is still missing. It is prepared for a
   human or an accountant to file - the workplace does not file.
4. **Month end is a checklist with evidence.** Each line states what proved it.

## The rule that outranks the rest

Nothing is posted, voided or edited in QuickBooks without the approval gate. Draft
entries are prepared, shown with the exact payload, and wait. A bookkeeping lane that
writes before it is approved is worse than no lane at all, because the damage is
invisible until an audit.

## When the connection is not there

Say what is missing, in one line, and offer the alternative: export the QuickBooks
report as CSV into `inbox/` and the same analysis runs from the file. Never imply a
connection that has not been tested.
