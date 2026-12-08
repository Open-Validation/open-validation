# Councils to visit yourself

Some councils' websites block automated downloads (bot checks, firewalls or logins), so their lists can't be
fetched by the helpers. Open each page in your browser, download the list (or use "Save as PDF" / copy the page
text) and upload it in a Claude session. Once a council is done it is removed from this list.

Updated 2026-12-08. **3 councils still to do**, **8 lists whose currency couldn't be settled**, **45 councils with missing supporting documents**, and **9 Welsh loose ends**.

## 1. Still to do

Your hand-check of 7 December 2026 settled 17 of the 18 councils that were here. What's left is below: a list, or the
document that holds its triggers, still hasn't been captured.

| Council | Code | What blocks it | Page | What to send | Why |
|---|---|---|---|---|---|
| Brighton and Hove City Council | BNH | Incapsula bot check | https://www.brighton-hove.gov.uk/planning/planning-applications/local-requirements-and-planning-application-forms | the householder, listed building, outline, advert and other checklists (the full planning one is done) | Only the full-planning checklist has been captured (the hand-check confirmed it's still the current one) |
| North York Moors National Park Authority | NYMNPA | Cloudflare | https://www.northyorkmoors.org.uk/planning/planning-applications-and-planning-advice/planning-applications/forms-and-guidance | the householder and full application form packs (with their "Standard Local Validation Requirements" pages), the BNG Advice Note, and the design and access and heritage statement guidance notes | No standalone list; the page refers to a validation checklist inside the form packs. Only the two BNG items the page itself names are recorded |
| Staffordshire County Council | STS | 403 | https://www.staffordshire.gov.uk/planning/planning-applications/making-application | the A to Z Guide that goes with Checklists 1-4 | The checklists only give item titles; the triggers are in the A to Z Guide, so every item is "may be asked for" at low confidence |

## 2. Check these lists are still the newest

Your hand-check covered all 58 councils that were here. These 8 couldn't be settled: the page had no date to compare,
was blocked, or showed no list at all. Each council's `_lpa.yaml` says what the check found.

| Council | Code | Page to check | Why it couldn't be settled |
|---|---|---|---|
| Eastleigh Borough Council | EAT | https://www.eastleigh.gov.uk/media/16280/1375261-local-validation-list-2026.pdf | The February 2026 PDF is still live, but the council's landing page now returns 404 |
| Elmbridge Borough Council | ELM | https://emaps.elmbridge.gov.uk/ebc_planning_noftr.aspx?requesttype=parseTemplate&template=PlanningValidCheckListStart.tmplt | The interactive checklist returned 403 |
| Erewash Borough Council | ERE | https://www.erewash.gov.uk/planning/apply-planning-permission | Requirements are in undated page sections |
| Horsham District Council | HOR | https://www.horsham.gov.uk/planning/planning-applications/local-and-national-requirements/development-management-local-information-requirements-for-validation | The page shows no version or date |
| Rutland County Council | RUT | https://www.rutland.gov.uk/planning-building-control/planning/apply-planning-permission | No local list on the page; the date we hold probably belongs to the Block Plan Guidance only |
| Sheffield City Council | SHF | https://www.sheffield.gov.uk/planning-development/planning-application-requirements/local-planning-guidance | Topic pages with no version date |
| South Kesteven District Council | SKE | https://www.southkesteven.gov.uk/planning-building-control/planning-development-management/step-by-step/planning-application-0 | No local list on the page (Planning Portal links only); a committee report was mentioned but not saved |
| City of Wolverhampton Council | WLV | https://www.wolverhampton.gov.uk/planning | No local list or checklist found on the site |

## 3. Missing supporting documents

These councils are done, but documents the list refers to weren't available. Sending them would let us fill the gaps.

| Code | What happened | What to send |
|---|---|---|
| WDE, SHA | Only part of the joint Local Requirements guide was captured (about 19 items known by title only; AWS human check) | the rest of the guide (about 40 pages), including Plans and Drawings |
| SWL | Only items A1-A9 of the Swale/Maidstone web checklist were captured (Cloudflare) | the other 35 items of the web checklist |
| COT | No Listed Building Consent checklist (Cloudflare) | the Listed Building Consent checklist |
| TOR | Only the matrix was available | the full guidance notes that go with the matrix |
| NEW | Matrix only (Cloudflare) | the guidance notes ('Summary of what is required and when') and the per-type checklists |
| ENPA | Separate document not in the pack | the Exmoor Biodiversity Trigger List (Sept 2026) |
| CBF | Supporting documents not in the pack. The Design Guide (adopted 1 Aug 2023), Parking Standards SPD (v2, June 2025) and the September 2025 transport and travel plan guidance were found on 8 December 2026 (public links on the council's web pages; the links inside the Validation Guide go to the council's internal SharePoint and ask for a staff sign-in) and the transport and travel plan thresholds updated | the per-type checklists, the ecology/trees and sustainability checklists, and SuDS guidance |
| SHO | Supporting documents not in the pack | the Information Checklist, the East Midlands air quality guidance and Lincolnshire's roads and SuDS guide |
| GOS | Supporting documents not in the pack | Hampshire's biodiversity checklist templates, the nutrient neutrality page and the CIL form |
| IOW | Supporting documents not in the pack | the nitrates position statement, SuDS SPD, self-build form and ground instability maps |
| BDG | Supporting documents not in the pack | the outline, reserved matters, listed building and s73 checklists, and the templates |
| STN | Supporting documents not in the pack | the biodiversity validation information and the waste guidance |
| NHE | Supporting documents not in the pack | the Key to the matrix (Feb 2025) |
| BUN | Supporting documents not in the pack | the householder checklist |
| TRF | Supporting documents not in the pack | the Sport England checklist table |
| BST | Supporting documents not in the pack | the screening forms and templates |
| NSM | Supporting documents not in the pack | the bat survey requirements |
| EXE | Supporting documents not in the pack | DfT 2007 Appendix B, the Devon waste SPD template and the Wildlife Assessment Check |
| NLN | Supporting documents not in the pack | the SuDS guidance, surface water checklist and YALPAG form |
| NEL | Supporting documents not in the pack | the heritage table and the householder flood form |
| DEB | Supporting documents not in the pack | the biodiversity checklist |
| PDNPA | Supporting documents not in the pack | the protected species form, the minerals/waste list and the application-type matrix |
| YDNPA | Supporting documents not in the pack | the occupancy, agricultural and farm questionnaires, FDA1 and the heritage guidance |
| HAS | Supporting documents not in the pack | ESCC travel plan guidance (2020) |
| CLD | Supporting documents not in the pack | the Biodiversity/Ecology/Geological validation checklist, the HIA tool and the Land Contamination Form |
| ERY | Supporting documents not in the pack | Appendices K (flood maps) and L (template FRA), the Sustainable Transport SPD (Appendices A and B), Affordable Housing SPD Appendix 7, the SuDS Combined Planning Note, the Flood Risk Note and the Design Code |
| DNC | Thresholds sit in other documents | Local Plan Appendix 7 (transport thresholds) and the Policy 22 text (town centre thresholds) |
| SUR | Supporting documents not in the pack | CIL, SuDS, BNG and tree guidance, the Biodiversity Statement template, the SAMM unilateral undertaking template and Affordable Housing guidance |
| WBK | Supporting documents not in the pack | the SuDS SPD, Contaminated Land Strategy, CIL Charging Schedule, BNG template and guidance, and the pre-application fees sheet |
| WIL | Supporting documents not in the pack | the biodiversity guidance page and map layers, the drainage technical checklist, the householder FRA form, heritage, nutrient neutrality, air quality, noise, BNG and DAS guidance |
| SWK | Five checklist pages weren't saved in the hand-check (works to trees, demolition in a conservation area, non-material amendment, discharge of condition, removal or variation of condition); their items are kept from the 5 November capture | those five checklist pages, saved as PDF |
| RCC | The forms page mentions separate advertisement, lawful development certificate and variation-of-condition checklists | those three checklists |
| ELI | East Lindsey has no local list; the page's "Guidance Notes" PDF wasn't saved | the Guidance Notes PDF (57 KB), to confirm |
| NED | The transport thresholds are in Derbyshire's guidance | Derbyshire County Council "Planning Streets and Places" (Sept 2024) |
| ECA | The transport thresholds are in the county's guidance | Cambridgeshire County Council Transport Assessment Guidelines (Sept 2019) |
| LEC | The transport and travel plan thresholds are in the county's guidance | Leicestershire Highway Design Guide Table PDP1 and Appendix C |
| LIC, NKE, WLI | The hand-check recorded exact file links only for Lincoln and the North Kesteven full list | the direct links to the North Kesteven householder, outline and listed building lists and all four West Lindsey lists |
| WRT | Documents the August 2026 list refers to | DGN3, the Environmental Protection SPD and the Parking Standards SPD |
| WOI, WSX | Documents the lists refer to | Woking: Climate Neutral Development Checklist and Climate Change SPD; West Sussex: Transport Assessment Methodology, Surface Water Drainage Proforma, Minerals and Waste Safeguarding Guidance |
| GRY | All 21 application-type pages, the hub and the "Further guidance on validation requirements" page are done (8 December 2026). Two linked advice pages weren't saved | optional: "Additional information ... to avoid planning conditions" (https://www.great-yarmouth.gov.uk/article/12440), "Common reasons why applications are invalid" (https://www.great-yarmouth.gov.uk/article/12441), and article 8302 if it turns out to be part of the list |
| MAI | The October 2026 checklist page was saved with its Part B sections (B1-B20) collapsed, so those items are known by title only | the checklist page saved again with every Part B section expanded |
## 4. Wales: things to check

All 25 Welsh planning authorities are in. In Wales a council's own list only binds major development
(article 22(4) of the Development Management Procedure (Wales) Order 2012), and most Welsh councils use
the national lists only. These are the loose ends.

| Council | Code | What to check | Page | What to send |
|---|---|---|---|---|
| Pembrokeshire County Council | PEM | The page mentions a council checklist, but no link follows it (still the case on 8 December 2026), so it's recorded as national-only. An old 2010 full-application checklist exists (https://www.pembrokeshire.gov.uk/objview.asp?object_id=3085) but isn't linked from the page and only covers plans | https://www.pembrokeshire.gov.uk/planning-applications/making-an-application | the checklist, if the page now links one (or the council's reply if you ask them) |
| City and County of Swansea | SWA | Cloudflare blocked downloads, so the page was read in a browser and summarised, not copied word for word | https://www.swansea.gov.uk/makingaplanningapplication | the page saved as PDF, to confirm there's still no local list |
| Cardiff Council | CRF | As Swansea: browser summary, not word for word | https://www.cardiff.gov.uk/makingaplanningapplication | the page saved as PDF, to confirm there's still no local list |
| Caerphilly County Borough Council | CAY | As Swansea: browser summary, not word for word. Its link goes to the old (2019) Welsh Government lists | https://www.caerphilly.gov.uk/make-a-planning-application | the page saved as PDF |
| Carmarthenshire, Merthyr Tydfil | CMN, MTY | Their pages link the old (2019, version 2) Welsh Government lists, not version 3 (May 2025). No change to our data: both are national-only | https://www.carmarthenshire.gov.wales/council-services/planning/planning-application-guide/validation | nothing needed; worth telling the councils |
| Ceredigion County Council | CGN | The links for checklists 19, 20 and 21 (fish tank, telecoms prior approval, hedgerow removal notice) open copies of the agricultural checklists 16-18 (rechecked 8 December 2026: the links are now separate, but the PDFs are still headed 16, 17 and 18) | https://www.ceredigion.gov.uk/resident/planning-building-control-and-sustainable-drainage-body-sab/planning-building-control/application-forms | the real checklists 19-21, and the adopted "Submission Guidance Notes" (only a 2013 consultation copy was found) |
| Gwynedd Council | GWN | Its one local item cites the SPG "Planning and the Welsh Language" (November 2009), which may have been replaced | https://www.gwynedd.llyw.cymru/en-gb/planning-building-control-and-listed-buildings/planning/submit-a-planning-application | the current Welsh language guidance the council uses |
| Conwy County Borough Council | CWY | The 2016 list refers to documents that weren't in the pack | https://www.conwy.gov.uk/en/Resident/Planning-Building-Control-and-Conservation/Planning-Applications/Local-Validation-List-LVL.aspx | the Affordable Housing Viability Proforma and the SPGs it names (LDP5 Biodiversity, Parking Standards, Planning Obligations, LDP11 Landscape Sensitivity) |
| Bannau Brycheiniog National Park Authority | BBNPA | The page links supporting guidance that wasn't in the pack | https://www.beacons-npa.gov.uk/wp-content/uploads/Validation-Requirements-updated-Nov-2018-2.docx | "Bat Survey Assessment for Householder Applications" and the heritage impact and pre-application consultation guidance it links |

## Worth a quick look (done, but a newer list may exist)

| Council | Code | Why | Page |
|---|---|---|---|
| London Borough of Havering | HAV | Done from the 2024 checklists; a validation list consultation exists on consultation.havering.gov.uk (not reachable) | https://consultation.havering.gov.uk/planning/local-validation-list |
| Devon County Council | DEV | Done for waste and Regulation 3; the minerals form is on devoncc.sharepoint.com (not reachable) | https://www.devon.gov.uk/planning/document/validation-requirements-2/ |
| Cambridge City Council / South Cambridgeshire | CAB, SCA | Done from the separate 2025-26 checklists; a joint Greater Cambridge list was consulted on until 28 July 2026 and is not yet adopted | https://www.greatercambridgeplanning.org/the-planning-application-process-and-advice/planning-application-validation-checklists |
| Newcastle, North Tyneside, Gateshead | NET, NTY, GAT | Done from the joint Tyneside Validation Checklist (2024, Jan 2025 issue). South Tyneside (STY) has now been redone from the joint 'Tyneside Validation Checklist update 2026' (Oct 2026), but Newcastle's new site still links the Jan 2025 file (re-uploaded Nov 2026). If the other three have adopted the 2026 update, they should be redone from it | https://new.newcastle.gov.uk/planning-and-building-control/planning-validation |
| Solihull Metropolitan Borough Council | SOL | Done from the January 2020 list; a search hinted at a Cabinet decision on 4 February 2026 adopting a revised checklist, but the committee site resets connections | https://www.solihull.gov.uk/planning-and-building-control/local-validation-checklist |
| Stockport Metropolitan Borough Council | SKP | Done from its list PDF; the council's main pages are behind CloudFront, so the 'latest' check rests on search snapshots and committee papers | https://www.stockport.gov.uk/ |
| Tameside Metropolitan Borough Council | TAM | Done from the July 2025 guidance notes, a scanned PDF read by OCR; worth a human check of the quotes against the PDF | https://tameside.gov.uk/planning/consultation/fullplanningconsent |
| North Somerset Council | NSM | Done from the list 'Adopted 12 December 2023' and marked outdated; the council's page says it was reviewed in December 2025. If the review re-adopted it, the status should be current | https://www.n-somerset.gov.uk/ |
| Central Bedfordshire Council | CBF | Done from the Validation Guide v1.0 (Feb 2024), adopted after the Jul-Sep 2024 consultation on a date we couldn't find. If adopted on or after 7 Dec 2024, the status should be current | https://www.centralbedfordshire.gov.uk/planning-and-building/planning-application-checklists |
| North East Derbyshire District Council | NED | Done from the March 2025 list and marked current, but adoption is unconfirmed: a hand-checker found it linked only from the consultation news item, which calls it the January 2025 consultation draft. If it was never adopted, the status needs revisiting | https://www.ne-derbyshire.gov.uk/planning-and-building-control/planning/planning-applications/making-a-planning-application |
| Amber Valley Borough Council | AMB | The council no longer links the April 2012 list we hold, only per-type checklists from about 2011; worth checking which is current | https://www.ambervalley.gov.uk/ |
