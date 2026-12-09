# SME Relationship Manager Assistant

An AI assistant that helps Commercial Bank of Dubai's SME Relationship Managers find information, prepare for customer meetings and follow up afterwards.

## Language

**Customer**:
A small or medium-sized business in the UAE that banks with CBD and is looked after by a **Relationship Manager**.
_Avoid_: Client, account, SMB

**Contact**:
A person who acts for a **Customer**, such as an owner, finance director or authorised signatory.
_Avoid_: Customer (for the person), client

**Relationship Manager (RM)**:
A CBD banker who owns a **Portfolio** and is the assistant's primary user.
_Avoid_: Banker, account manager, user

**Portfolio**:
The set of **Customers** assigned to one **Relationship Manager**.
_Avoid_: Book, client list

**Team Lead**:
A CBD manager who oversees a team of **Relationship Managers** and can see their **Portfolios**.
_Avoid_: Supervisor, admin

## Customer banking

**Facility**:
A credit line or loan that CBD has granted to a **Customer**, with a limit and an expiry date.
_Avoid_: Loan (as the general term), credit line

**KYC Review**:
The periodic re-verification of a **Customer**'s identity, ownership and risk profile, due on a set date.
_Avoid_: KYC refresh, re-KYC

## Policy & Product Q&A

**Reference Document**:
An approved CBD policy, product sheet or pricing document that Policy & Product Q&A answers from.
_Avoid_: Knowledge article, source, doc

**Effective Version**:
The version of a **Reference Document** in force today. Earlier versions are **Superseded** and are never used to answer.
_Avoid_: Latest version, current doc

**Restricted Document**:
A **Reference Document** that only certain roles, such as **Team Leads**, may see. Answers given to anyone else never draw on it.
_Avoid_: Confidential doc, private doc

## Daily Digest

**Alert**:
One signal about one **Customer** that needs the **Relationship Manager**'s attention; it always has exactly one **Alert Type**.
_Avoid_: Notification, flag, event

**Alert Type**:
The kind of an **Alert**: Overdraft Limit Breach, KYC Review Due, Facility Expiry, Unusual Payment or Customer News.
_Avoid_: Alert category

**Daily Digest**:
A **Relationship Manager**'s ranked list of **Customers** to contact today, each shown with its **Alerts** and a short reason to call.
_Avoid_: Morning report, alert feed, dashboard

## Meeting follow-up

**Meeting Notes**:
The **Relationship Manager**'s rough record of a meeting with a **Customer**, typed, dictated or uploaded as a transcript; the input from which a **Call Report** is drafted.
_Avoid_: Minutes, call notes

**Call Report**:
The structured CRM record of one meeting with a **Customer**: summary, Customer needs, **Sales Opportunities** and risks.
_Avoid_: CRM entry, meeting log, visit note, interaction

**Sales Opportunity**:
A product need identified for a **Customer** that the **Relationship Manager** may pursue.
_Avoid_: Lead, upsell, cross-sell

**Follow-up Task**:
An action arising from a meeting, with an owner and a due date.
_Avoid_: Action item, to-do, reminder

**Draft**:
Anything the assistant produces that has not yet been approved by a **Relationship Manager**, such as a **Call Report**, **Follow-up Task** or email to a **Contact**. Only approval turns a Draft into a record.
_Avoid_: Suggestion, proposal, pending item
