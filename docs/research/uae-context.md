# UAE context: AI Assistant for SME RMs at Commercial Bank of Dubai (CBD)

Researched 2026-12-08. Each fact has its source and date. **[UNVERIFIED]** marks a claim that rests only on secondary sources or on a page that could not be opened. "Accessed" means the date the page was read for this note.

---

## 1. LLM hosting options in the UAE (data residency)

### 1.1 Azure OpenAI / Microsoft Foundry: UAE North
Source: Microsoft Learn, *Region availability for Foundry Models sold by Azure*, updated 2026-10-19. https://learn.microsoft.com/en-us/azure/foundry/foundry-models/concepts/models-sold-directly-by-azure-region-availability
- **Processing rules from the Microsoft page.** Data at rest stays in the Azure geography ("Middle East and Africa"). Inference location depends on the deployment type:
  - **Global**: "might be processed in any Azure region where the model is deployed".
  - **Data Zone**: processed within the US, EU or APAC zone only. **There is no Middle East data zone.** For MEA the Data Zone tables say "Not available".
  - **Standard/Regional and Regional Provisioned**: prompts and responses are processed in the deployment's own region.
- **In-UAE inference (Regional Provisioned Managed, PTU) in uaenorth:** gpt-4.1, gpt-4o (3 versions), gpt-5-mini, gpt-5.1, gpt-5.6-sol, gpt-6-sol, o1, o3-mini, o4-mini.
- **In-UAE pay-as-you-go (Standard/Regional) in uaenorth:** embeddings only (text-embedding-3-large, text-embedding-3-small, ada-002) plus whisper. **There is no pay-as-you-go GPT chat model with in-region processing.**
- **Global Standard in uaenorth** has the full current list: GPT-5.x, GPT-6.x up to gpt-6.2-sol (2026-11-17), plus Llama 3.3/4, Mistral Large 3, DeepSeek V3.2/V4, Cohere Command A and others. **Inference may leave the UAE.**
- **UAE Central** (Abu Dhabi) does not appear in any Foundry model table, so it has no Azure OpenAI models.
- Conflicting Microsoft Q&A forum answers exist on whether UAE North inference stays in-country. Rely on the official page above and get written contractual confirmation from Microsoft. **[Forum answers UNVERIFIED]** https://learn.microsoft.com/en-us/answers/questions/5634629/

### 1.2 AWS: me-central-1 (UAE)
- Amazon Bedrock became generally available in the UAE region on 2025-09-29. https://aws.amazon.com/about-aws/whats-new/2025/09/amazon-bedrock-middle-east-uae-region
- AWS defines three routing modes. **In-Region**: "requests never leave the AWS Region". **Geo**: stays within a geography. **Global**: "any supported commercial Region worldwide", with no data-residency constraint. Source: *Regional availability by models*, accessed 2026-12-08. https://docs.aws.amazon.com/bedrock/latest/userguide/models-region-compatibility.html
- **me-central-1, In-Region:** only **Amazon Nova Pro** (In-Region and Geo) and **Amazon Nova Lite**.
- **me-central-1, Global only (data leaves the UAE):** all Claude models (Opus/Sonnet/Haiku 4.5 to 5.5, Fable/Mythos 5.x), OpenAI GPT-5.6 Sol/Terra/Luna, Grok 4.6/4.7, Kimi K3, Nova 2 Lite.
- Conclusion: on AWS, the only frontier-class models are reached through Global cross-Region inference. That fails CBUAE's rule that confidential data must stay in the UAE unless an exception is approved (see 2.1).

### 1.3 Google Cloud
- Google Cloud has no UAE region. Its Middle East regions are me-central1 (Doha, Qatar), me-central2 (Dammam, Saudi Arabia) and me-west1 (Tel Aviv). Source accessed 2026-12-08. https://cloud.google.com/compute/docs/regions-zones
- The locations page (updated 2026-03-27) lists the Gemini API in Vertex AI as a "globally available product". https://cloud.google.com/about/locations
- **No in-UAE public-cloud Gemini option was found.** On-prem Gemini through Google Distributed Cloud was not researched. **[UNVERIFIED]**

### 1.4 Oracle Cloud (OCI): Dubai and Abu Dhabi
Source: *Generative AI Models by Region*, page undated (© 2026), accessed 2026-12-08. https://docs.oracle.com/iaas/Content/generative-ai/model-endpoint-regions.htm
- **UAE East (Dubai), me-dubai-1:**
  - On-demand: Cohere Command A Vision and Cohere Embed 4.
  - Dedicated AI cluster: Cohere Command A and A Reasoning, Llama 3.3 70B, gpt-oss-120b and gpt-oss-20b.
  - Generative AI has been available in Dubai since 2025-04-25. https://docs.oracle.com/iaas/releasenotes/generative-ai/new-region-dubai.htm
- **UAE Central (Abu Dhabi), me-abudhabi-1:**
  - Dedicated clusters only: Cohere Command A Vision, Embed 4, Rerank 3.5, Llama 4 Maverick and Scout, Llama 3.3 70B, gpt-oss-120b and gpt-oss-20b.
  - Generative AI launched in Abu Dhabi on 2026-05-05. https://docs.oracle.com/iaas/releasenotes/generative-ai/abu-dhabi-region.htm
- Neither UAE region offers Gemini or Grok models.

### 1.5 Sovereign and local options (G42 / Core42, Jais, Falcon)
- **CBUAE Sovereign Financial Cloud Services Infrastructure (SFCSI):** announced with Core42, a G42 company, on 2026-02-25.
  - It is a "centralised, highly secure, dedicated and isolated infrastructure" for licensed financial institutions (LFIs).
  - It offers AI-powered automation, analytics and multi-cloud management in one framework.
  - It is part of CBUAE's Financial Infrastructure Transformation (FIT) programme.
  - Whether use is **mandatory**, and which hyperscaler sits underneath, is not stated. **[UNVERIFIED]**
  - https://www.thenationalnews.com/business/banking/2026/02/25/uae-central-bank-and-core42-to-develop-sovereign-financial-cloud-infrastructure/
- **Core42 products:**
  - Sovereign Private Cloud, Sovereign Enabled Public Cloud, the **Compass** API (50+ open and closed models, billed per token) and Sovereign AI Infrastructure (dedicated GPUs for gpt-oss, Llama, Gemma, Mistral or your own models).
  - Core42 says these GPUs "sit in Core42 data centers in the UAE" and that prompts and outputs are processed in-country (vendor claim).
  - Source accessed 2026-12-08: https://www.core42.ai/products/ai-cloud
- **Core42 and Microsoft Azure precedent:** in March 2024 First Abu Dhabi Bank adopted Core42's sovereign controls platform, built on Azure. https://news.microsoft.com/en-xm/2024/03/07/first-abu-dhabi-bank-unlocks-new-business-excellence-opportunities-with-core42-supported-by-microsoft/
- **Jais 2** (Inception/G42, MBZUAI and Cerebras):
  - Released 2025-12-09. 70B parameters, trained on 600B Arabic tokens. Covers MSA, Arabic dialects and English.
  - **Apache 2.0** licence. The Hugging Face repo is gated: you accept its conditions before downloading.
  - An 8B variant also exists.
  - https://mbzuai.ac.ae/news/inception-cerebras-and-mbzuai-release-jais-2-the-next-generation-of-the-worlds-leading-arabic-open-weight-llm/ and https://huggingface.co/inceptionai/Jais-2-70B-Chat
- **Falcon-H1 Arabic** (TII, Abu Dhabi):
  - Released 2026-01-05 in 3B, 7B and 34B sizes. Hybrid Mamba-Transformer. Context window is 128K tokens (3B) and 256K tokens (7B/34B).
  - TII reports Open Arabic LLM Leaderboard (OALL) scores of about 62% (3B), 71.7% (7B) and about 75% (34B). These are self-reported.
  - https://huggingface.co/blog/tiiuae/falcon-h1-arabic
  - Earlier Falcon-H1 models use the "Falcon-LLM License", which is Apache-2.0-based (https://huggingface.co/tiiuae/Falcon-H1-34B-Instruct). **The licence for the Arabic variant is not confirmed. [UNVERIFIED]**

### 1.6 Open-weight models for on-prem deployment
- **Qwen3** (Alibaba, 2025-04-28): released under Apache 2.0, covering 119 languages and dialects. https://qwenlm.github.io/blog/qwen3/
- **Llama 3.3:**
  - Commercial use is allowed.
  - A separate licence from Meta is needed above 700M monthly active users.
  - Users must display "Built with Llama" and follow Meta's Acceptable Use Policy.
  - https://dev.meta.ai/llama/llama3_3/license
- **OpenAI gpt-oss-20b/120b:** offered in-region on OCI Dubai and Abu Dhabi (see 1.4) and on Core42 (see 1.5).
- **Mistral Saba** (24B, Arabic and South Asian languages, 2025-02): Mistral's docs now mark it **retired** in favour of Mistral Small 4. https://docs.mistral.ai/models/mistral-saba-25-02
- No neutral, recent Arabic benchmark comparing these models was found. Leaderboard claims come from each vendor. **[UNVERIFIED]**

### 1.7 Multilingual (Arabic + English) embedding models for on-prem use
- **BAAI bge-m3:**
  - MIT licence, 100+ languages, up to 8,192 tokens.
  - Supports dense, sparse and multi-vector retrieval, which suits hybrid RAG.
  - https://huggingface.co/BAAI/bge-m3
- **Qwen3-Embedding (0.6B / 4B / 8B):**
  - Apache-2.0 licence, 100+ languages, 32K-token context.
  - The 8B model ranked first on the MTEB multilingual leaderboard (score 70.58) as of 2025-06-05.
  - https://huggingface.co/Qwen/Qwen3-Embedding-8B
- **intfloat multilingual-e5-large:** MIT licence, about 100 languages, maximum 512 tokens. https://huggingface.co/intfloat/multilingual-e5-large
- **Managed alternatives inside the UAE:** Azure text-embedding-3 runs in-region in UAE North (1.1). OCI offers Cohere Embed 4 on-demand in Dubai (1.4).

---

## 2. Regulation relevant to an AI assistant at a UAE onshore bank

### 2.1 CBUAE Outsourcing Regulation for Banks: Circular 14/2021, dated 2021-05-31
Source: https://www.centralbank.ae/media/vvcmsuph/2021-05-31-outsourcing-reg-final_1.pdf
- **Art. 6.1:** the "Master System of Record, which includes all Confidential Data, is continuously maintained and stored within the UAE."
- **Art. 6.3:** customers' Confidential Data "must not be shared outside the UAE without Central Bank approval **and** obtaining prior written consent from the customer". The bank must also get the customer's written acknowledgement that the data may be accessed in foreign legal proceedings.
- **Art. 1.6:** "Confidential Data" means account or other data about an identified or identifiable customer. This covers prompts that contain SME client data.
- **Art. 6.4 to 6.6:** banks may not use providers in jurisdictions with weaker safeguards, or with laws that limit supervisory access.
- **Art. 8.1:** a **prior notice of non-objection** from CBUAE is required before outsourcing any *material* activity.
- **Art. 8.2:** CBUAE will generally *not* allow outsourcing of core banking activities or of key management and control functions (risk, compliance, internal audit and others).
- **Art. 3:** banks must keep an outsourcing register.
- **Art. 13.3:** all existing contracts had to comply by 2023-12-31.
- **Implication:** sending SME client data to an LLM endpoint outside the UAE (AWS Global, Azure Global Standard) needs CBUAE approval *plus* consent from each customer, which is impractical. Use in-UAE processing instead: Azure Regional PTU in UAE North, OCI in Dubai or Abu Dhabi, Core42, or on-prem.

### 2.2 CBUAE guidance on AI/ML
- **Joint *Guidelines for Financial Institutions Adopting Enabling Technologies*:**
  - Issued 2021-11-15 by CBUAE, SCA, DFSA and FSRA. Covers APIs, big data/AI, biometrics, cloud and DLT. https://www.centralbank.ae/media/mushwxyg/uae-regulatory-authorities-jointly-issue-guidelines-for-financial-institutions-adopting-enabling-technologies-en.pdf
  - **AI principles 2.19 to 2.24:** a documented governance framework; board and senior management accountable for AI outcomes; models "reliable, transparent and explainable" in proportion to materiality; reviews of reliability, fairness and accuracy before deployment and periodically after; ethical and fair outcomes; "plain language disclosure" to customers about AI use.
  - **Cloud principles 2.5 to 2.11:** assess materiality and raise supervisory concerns *before* any material cloud arrangement; ensure auditability; data handling must comply with applicable law.
  - Text taken from the ADGM-hosted copy, which is marked "Draft for Discussion". Final wording may differ slightly. https://assets.adgm.com/download/assets/Guidelines-for-Financial-Institutions-Adopting-Enabling-Technology.pdf/88084f2a7a6711ef9bdede6d9abe470f
- **CBUAE *Guidance Note on Consumer Protection and Responsible Adoption and Use of AI/ML*:**
  - Published 2026-02-11 and announced 2026-02-23. Non-binding, but sets supervisory expectations.
  - Expectations include:
    - an AI governance framework proportionate to the institution;
    - an **AI model inventory**, including externally hosted models;
    - periodic bias testing;
    - explainability;
    - disclosure of AI use **in Arabic and English**;
    - customers' right to request human review and to challenge decisions;
    - three oversight models (in the loop, on the loop, out of the loop), with *out of the loop* only for "low-risk, non-material processes";
    - the institution stays accountable for third-party and cloud AI, with due diligence and independent cybersecurity reviews.
  - Covers GenAI and LLMs and focuses on "high-impact decisions".
  - Sources: Pinsent Masons, 2026 (https://www.pinsentmasons.com/out-law/news/uae-central-bank-responsible-ai-guidance-financial-sector); Hadef & Partners, 2026-04-08 (https://hadefpartners.com/news-insights/insights/ai-in-banking-finance-in-the-uae-2026-legal-regulatory-considerations/).
  - The official rulebook page returned HTTP 403 and could not be read. The details above come from law-firm summaries. https://rulebook.centralbank.ae/en/rulebook/guidance-note-consumer-protection-and-responsible-adoption-and-use-artificial-intelligence **[Primary text UNVERIFIED]**
- The Guidance Note supplements, and does not replace, the CBUAE **Model Management Standards** (2022). Source: Hadef & Partners, above.

### 2.3 UAE Federal PDPL (Decree-Law 45/2021)
- **Banking carve-out:** Art. 2 excludes "banking and credit personal data and information" that has its own legislation regulating its protection and processing. The relevant rules are the CBUAE framework and Federal Law 6/2010 on Credit Information.
  - Sources: DLA Piper (https://www.dlapiperdataprotection.com/?t=law&c=AE) and CMS.
  - The official portal (uaelegislation.gov.ae) returned 403 and could not be read. **[Exact Art. 2 wording UNVERIFIED]**
- **Executive Regulations:** still unpublished as of 2025-01-06 (DLA Piper). Later secondary sources say they were still unpublished in November 2026. **[UNVERIFIED]**
- **Federal Authority for AI and Data:** approved 2026-06-14. It absorbs the AI Office, the UAE Data Office and TDRA's digital-government function. FTI Consulting says it creates no new legal obligations yet. https://mediaoffice.ae/en/news/2026/june/14-06/mohammed-bin-rashid-approves-establishing-artificial-intelligence-and-data-authority
- **Bank secrecy:** Art. 120 of the Central Bank Law (Decretal Federal Law 14/2018) keeps customer account data confidential and bars disclosure to third parties "without the written permission of the customer". Source: CMS, 2021-06-22. https://cms.law/en/omn/legal-updates/uae-central-bank-consumer-protection-regulation-a-new-era-in-personal-data-protection-for-uae-banks

### 2.4 CBUAE conduct rules for customer communications
- **Consumer Protection Regulation (C 8/2020, in force from 2020-12-25) and Standards:**
  - Applies to natural persons and sole proprietors.
  - Requires: informed, express consent before sharing data with third parties or using it for direct marketing; a log of staff access to customer data; encryption of data sent to third parties; breach notification; retention of at least 5 years after the relationship ends.
  - Source: CMS (link above).
- **SME Customer Protection Regulation (Circular 2/2026, dated 2026-02-17)** replaces the 2021 SME Market Conduct Regulation (1/2021). It takes effect 6 months after Gazette publication. Key duties:
  - Key Facts Statement before contracting.
  - 60 days' notice of changes to terms or fees.
  - Product benefits shown without exaggeration.
  - Suitability assessed by SME category.
  - No tied selling.
  - Complaints acknowledged within 2 business days and answered within 30.
  - A dedicated data protection function.
  - Minimum data collection.
  - 5-year record retention.
  - Source: CMS, 2026-04-10. https://cms.law/en/are/legal-updates/new-sme-customer-protection-regulation-marks-a-shift-in-uae-central-bank-approach
  - **This applies directly to RM outreach that an assistant drafts.** The exact effective date is not confirmed. **[UNVERIFIED]**

### 2.5 National AI policy and cybersecurity
- **UAE Charter for the Development and Use of AI** (July 2024; u.ae page updated 2026-07-03) has 12 principles, including human oversight, algorithmic bias, data privacy, transparency, governance and accountability, and compliance with laws. Whether it is binding is not stated. https://u.ae/en/about-the-uae/strategies-initiatives-and-awards/policies/Ai/The-UAE-Charter-for-the-Development-and-Use-of-Artificial-Intelligence
- **UAE Information Assurance:**
  - TDRA's IA Regulation v1.1 (2020) was succeeded by the Cyber Security Council's **IA Standard v2.1 (Nov 2025)**, which applies to federal entities and critical information infrastructure (CII). https://u.ae/en/information-and-services/justice-safety-and-the-law/cyber-safety-and-digital-security/uae-information-assurance-regulation
  - Whether it binds CBUAE-licensed banks is unclear. One secondary source says CBUAE told firms in October 2025 it was not mandatory for them. **[UNVERIFIED]**

### 2.6 AML/KYC: periodic review
- **CBUAE *AML/CFT Guidelines for Financial Institutions* (July 2023), §6.3.6:**
  - CDD for High Risk Customers must be updated "more frequently". Low-risk customers may be updated "less frequently" if there is no suspicion.
  - Each bank must "establish clear rules per customer risk category with respect to the **maximum period** of time" between reviews.
  - **CBUAE sets no fixed intervals.** Each bank defines its own.
  - Event-driven review triggers: contradictory information; a material change in ownership or legal structure; legal proceedings; adverse media; a qualified audit opinion; suspicious transactions.
  - https://rulebook.centralbank.ae/sites/default/files/en_net_file_store/CBUAE_EN_3945_VER2.pdf
- **Business risk assessment** "at least annually" in most cases (same source).
- **Newer guidance:** CBUAE issued *Guidance for LFIs on CDD and Record Keeping* (2025-11-06) and updated its AML/CFT/CPF guidance on 2026-04-16. The PDFs returned 404 and could not be read. **[Contents UNVERIFIED]** https://www.wam.ae/en/article/bzqun23-cbuae-updates-amlcftcpf-guidance-for-licensed
- The common "1 / 3 / 5 years for high / medium / low risk" pattern is **industry practice, not a CBUAE rule**. Present it as an assumption.

---

## 3. Commercial Bank of Dubai (CBD)

### 3.1 Business and SME banking proposition (cbd.ae, accessed 2026-12-08)
- **Business account packages:**
  - **Essential**: minimum balance AED 100k, "Dedicated Relationship Manager".
  - **Premium**: AED 350k, "Private relationship management" and branch-based RM.
  - **Gold**: AED 1m, "Dedicated Business Banking Relationship Manager to provide pro-active account management". https://www.cbd.ae/business/accounts and https://www.cbd.ae/business/accounts/gold
- **UP by CBD** (launched July 2026): a mobile bank for micro and small businesses, with fast onboarding and a zero-balance account. https://www.cbd.ae/business
- **Digital channel:** the iBusiness mobile and online platform covers trade, CBD Wallet, and cash and liquidity management (same source).
- **FY2025:** profit before tax AED 3.84bn (+15.6%) and net loans above AED 100bn. Reported as "highest SME NPS in more than three years", with no NPS figure given. https://gulfnews.com/business/banking/commercial-bank-of-dubai-posts-record-2025-profit-as-loans-pass-dh100b-1.500416189
- **9M 2026 press release (2026-10-21):**
  - Profit before tax AED 2,948m (+4.1%); return on equity 21.38%.
  - Total assets AED 167.9bn; net loans AED 109.6bn; deposits AED 112.2bn; CASA 50%; NPL ratio 2.98%.
  - Ratings: Fitch A- and Moody's Baa1.
  - The press release states the bank is "investing in AI, innovation and digitisation".
  - https://www.cbd.ae/aboutus/media-centre/press-room/news/id/efe579ff-458f-66de-b8c5-ff0b00b6b24a
- **No public figures** were found for SME customer numbers, the SME loan book, RM headcount or portfolio size per RM. **[Not public / UNVERIFIED]**

### 3.2 Digital, AI and technology partners (public statements only)
- **Microsoft:**
  - Copilot "Promptathon" with a rollout to **800+ employees** (2025-01-31). https://www.tahawultech.com/channel/commercial-bank-of-dubai-advances-uaes-ai-vision-through-copilot-promptathon-with-microsoft/
  - Azure customer story (2024-07-25): AKS, App Service, API Management, Logic Apps, Azure DevOps; lists Azure OpenAI and GitHub Copilot as used.
  - Reported outcomes: account opening cut to about 2 minutes; about 20k new clients a month; client base 4x in 4 years. https://www.microsoft.com/en/customers/story/1794733067648840156-commercial-bank-of-dubai-azure-banking-and-capital-markets-en-united-arab-emirates
- **HPE GreenLake private cloud hosted by du:** for moving core banking to hybrid cloud (May 2024). https://www.hpe.com/us/en/newsroom/press-release/2024/05/hewlett-packard-enterprise-and-du-to-accelerate-commercial-bank-of-dubais-digital-innovation-and-enhance-customer-experience.html (page timed out; based on search excerpt)
- **Core banking:** ITS **Ethix** (upgrade reported by FinTech Futures; date not confirmed). https://www.fintechfutures.com/?p=970792 **[UNVERIFIED date]**
- **Comarch Wealth Management:**
  - Behind CBD Invest. The AI expansion was signed 2026-11-02.
  - Plans GenAI, agents, predictive analytics and adviser meeting preparation.
  - https://www.comarch.com/finance/news/expanding-our-partnership-with-commercial-bank-of-dubai-with-ai-capabilities/
- **Zamp:** exploring self-learning AI agents for operations "with human oversight", private-cloud or on-prem capable (2026-11-19). https://www.prnewswire.com/news-releases/zamp-to-power-ai-driven-operational-transformation-at-commercial-bank-of-dubai-cbd-302944871.html
- **Other AI partners:**
  - PwC ME AI memorandum of understanding (Aug 2023). https://fintech.global/2023/08/30/commercial-bank-of-dubai-and-pwc-to-collaborate-on-ai/
  - Accenture AI and data literacy programme. https://www.consultancy-me.com/news/10450/commercial-bank-of-dubai-launches-ai-and-data-training-program-with-accenture
  - Silent Eight, AI name screening. **[UNVERIFIED]**
- **Commercial Bank Money Token (CMBT) sandbox:** CBD became the first non-European member in September 2026 (9M press release).
- **CRM vendor:** **no public statement found** for Salesforce, Dynamics or any other CRM. **[UNVERIFIED]**

### 3.3 Brand
- **Logo (SVG):** https://www.cbd.ae/images/default-source/3-in-1-cut/cbd-logo.svg?Status=Master&sfvrsn=effb026b_1. A HEAD request returned 200 `image/svg+xml`. Not downloaded.
- **Colours, from cbd.ae CSS (`/Assets/dest/css/styles.css`, `redesign-widgets.css`, v=19), accessed 2026-12-08:**
  - **Primary teal `#006E7D`**: the most frequent brand colour, 223 uses.
  - Dark teal `#034142`.
  - Blue accent `#0478AA`.
  - Redesign variables: `--redesing-dark-green-color: #007680`, `--redesing-green-color: #C0DF16` (lime), `--redesign-dark-gold-color: #DAEB87`, `--redesing-gold-color: #F3F7D6`, `--redesign-dark-navy-color: #101828`, `--redesing-black-color: #1F2022`, `--redesign-light-grey: #F2F3F3`.
  - Text grey `#353535`.
  - Segment colours: Private `#7C7050`, Elite `#7D7E7F`.
  - Variable names are spelled as they appear in the CSS, including "redesing".

---

## 4. Business-benefit benchmarks

### 4.1 How RMs spend their time
- **McKinsey**, *Agentic AI is here. Is your bank's frontline team ready?*:
  - "in many commercial banks, relationship managers spend just 25 to 30 percent of their time in client dialogue, far below RMs in top-quartile institutions".
  - Based on about 400 US and Canadian bankers.
  - One commercial bank's RMs using AI-generated lead lists got **2x the conversion** of traditional lead sources.
  - https://www.mckinsey.com/industries/financial-services/our-insights/agentic-ai-is-here-is-your-banks-frontline-team-ready
  - The page timed out; figures are verbatim from search excerpts of mckinsey.com. **[Publication date UNVERIFIED]**
- **"Up to 60% of RM time on internally-facing admin"** (US commercial banks): attributed to BCG by Backbase and Infosys, but **no BCG primary source was found**. **[UNVERIFIED]** https://www.infosys.com/iki/perspectives/ai-corporate-relationship-managers.html
- **Deloitte (2024):**
  - 82% of commercial banking RMs want more support from emerging technology.
  - 70% of commercial clients want human involvement.
  - 81% of clients say the RM is their preferred point of contact.
  - https://www.deloitte.com/us/en/pages/financial-services/articles/supercharged-banking-client-services-relationship-management
- No published split of RM time between meeting preparation and post-meeting notes was found for UAE or GCC banks. **[Gap]**

### 4.2 GenAI productivity figures
- **Morgan Stanley, AI @ Morgan Stanley Assistant:**
  - **over 98% of advisor teams** use it actively.
  - Document access rose from 20% to 80%.
  - It moved from answering about 7,000 questions to "any question" over 100k documents.
  - https://openai.com/index/morgan-stanley/ (undated; about Oct 2024)
- **Morgan Stanley, Debrief** (launched June 2024):
  - Built on Whisper and GPT-4. With client consent, it creates meeting notes, pushes them into the CRM and drafts follow-up emails, which the adviser edits.
  - Saves about **30 minutes per one-hour client meeting** (Celent; advisor quote in Morgan Stanley's press release).
  - Follow-ups "that used to take days now happen within hours" (OpenAI case study).
  - Celent: https://www.celent.com/v1/downloader/Morgan_Stanley_Wealth_Management_Debrief_Model_Wealth_Manager_One_Pager_8fe3273627.pdf
  - Press release: https://www.morganstanley.com/press-releases/ai-at-morgan-stanley-debrief-launch. The page reset during fetch; figure taken from search excerpt. **[Partially UNVERIFIED]**
- **Accenture (2024-02-28):**
  - **73%** of US bank employees' time has high potential to be affected by GenAI: 39% automation and 34% augmentation.
  - RMs are in the augmentation group ("prepare for and run meetings").
  - Early adopters could gain **22–30% productivity** over 3 years.
  - This is a task-exposure model, not a measured result.
  - https://www.accenture.com/us-en/insights/banking/generative-ai-banking
- **BCG (2026-12-03), corporate banking:**
  - Examples of **3–5% revenue uplift** with productivity gains of **up to 30%**, from combined credit and RM support.
  - Lending decisions that take up to 10 weeks could shrink to days.
  - https://www.bcg.com/x/the-multiplier/how-ai-delivers-value-corporate-banking
- **McKinsey (Dec 2023):** GenAI could add **$200–340bn a year** for banks (9–15% of operating profit). https://www.mckinsey.com/industries/financial-services/our-insights/capturing-the-full-value-of-generative-ai-in-banking
- **McKinsey, corporate and investment banking (CIB):** productivity gains of 30–90% in core CIB activities, depending on the application. https://www.mckinsey.com/industries/financial-services/our-insights/been-there-doing-that-how-corporate-and-investment-banks-are-tackling-gen-ai
- **Secondhand McKinsey claims [UNVERIFIED]:**
  - "10–12 hours a week returned to each banker" and "about 40% coverage-ratio improvement" (via Backbase).
  - "+20% revenue per RM from a GenAI credit-memo agent".
  - "9% vs 5% portfolio growth for RMs using AI workbenches".
- **EY (2025-04-04):** 66% of banks expect GenAI to boost RM productivity through automated prospecting and outreach. https://www.ey.com/en_ca/insights/banking-capital-markets/using-gen-ai-to-redefine-the-commercial-banking-front-office
