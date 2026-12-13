# Maintenance audit

## Scope

Static review of the main branch at 41b2a74320407959181f9a1434883dfb40fb517a. No private-person searches or provider requests were performed.

| Finding | Status |
| --- | --- |
| Report uses Python eval on serialized data | Removed from proposed branch |
| Generated DOCX and local environment files could be accidentally tracked | Added ignore rules; already tracked files are not removed |
| Docker instructions point to an unverified third-party image | Removed the unverified commands |
| Provider pricing, authentication and availability claims | Unverified; documentation warning added |
| Recursive menus, broad exception handlers, shared global state | Not addressed |
| HTTP response status handling and access controls | Not addressed; avoid retrying denied access or bypassing restrictions |
| External provider URLs and service behavior | Not tested |
| Offline syntax and local Markdown links | Previous branch commit passed checks on Python 3.10–3.14 |

## Responsible maintenance

Use synthetic fixtures for tests. Never submit personal identifiers to providers for smoke tests. Do not log credentials, personal records or identifiers. Prefer official, authorized interfaces and stop on access denial or rate limits. For a privacy-preserving redesign, restrict scope to authorized organizational assets and consent-based self-audits, minimize stored data, and define deletion and retention requirements.

The checker only detects syntax failures and missing relative file targets in Markdown and HTML image references. It is not a security scanner, runtime test, or external link verifier.

## Second pass

- Git tree inspection confirmed all three relative README file targets exist: banner, maintenance audit and license.
- Added five synthetic regression tests for the offline checker, including malformed Python and missing documentation links.
- Added an offline GitHub Actions matrix for Python 3.10 through 3.14. It does not install application dependencies or import lookup modules. Passing checks establish syntax and local documentation-link validity only, not runtime or provider availability.

## Third pass

- Verified both completed Actions runs for commit 09059a8. The five Python matrix jobs passed in run 49071830537.
- Prevented malformed URLs and invalid UTF-8 documentation from crashing the checker; added two regression tests.
- Added Docker build-context exclusions for local credentials, virtual environments, caches, IDE metadata and generated reports. These exclusions do not remove files from the working tree or redact secrets already present in older images or Git history.
- Added a separate dependency vulnerability audit workflow. Its result is not yet known; dependency versions remain unchanged pending audit findings.

## Certificate Transparency repair

The crt.sh module now normalizes domain inputs, encodes the query using requests parameters, distinguishes HTTP and network failures from empty successful responses, checks JSON response shape, and rejects unrelated certificate names. Existing menu integration and result key are retained. Seven mocked runtime tests cover the module; live provider availability remains unverified. No private-person lookup functionality was modified.

## Vehicle specifications repair

Updated direct VIN decoding and model-year search in `plugins/plate.py`: distinguish HTTP/network/JSON failures, handle nullable and numeric fields, reject error-only decode results, normalize direct VIN inputs, encode make names, validate supported model years, and correct the rear automatic braking label. Existing menu entries remain. Automatic plate-to-VIN lookup was not implemented; NHTSA vPIC supplies vehicle specifications, not registration lookup. Ten synthetic runtime tests added. API documentation: https://vpic.nhtsa.dot.gov/api/ . Live requests and new test results remain unverified at commit time.

## Vehicle CLI follow-up

Verified commit 756c676 passed both static and mocked runtime tests in Actions run 49079419401. The vehicle submenu now uses a loop rather than recursive calls and handles invalid selections and EOF. The state and plate prompts can be cancelled. Network failures no longer print a misleading additional empty-result message. Plate/VIN pairings are explicitly identified as user-supplied and unverified; no plate-to-VIN provider was added. Five further runtime tests cover these changes. The original four vehicle menu options remain.

## Report formatting follow-up

Verified Actions run 49079603049 passed all five static matrix jobs and the mocked runtime job for commit fdadf6f. NHTSA official documentation confirms VIN decoding and make/year model search endpoints; an attempted direct model endpoint fetch was unavailable in the browsing environment, so live API availability is not established. Fixed generic DOCX table construction: reuse preallocated rows, grow as needed, render numeric and null values safely, and validate dimensions and record length before modifying the document. Added five synthetic inventory-only tests, including saving and reopening a DOCX. No personal-record collection, export scope or provider integration was expanded. New test results pending at commit time.

## Main menu and CLI lifecycle repair

Confirmed commit 805d28f passed the five static matrix jobs and the runtime job in Actions run 49079958001. The main menu now uses a loop, retains existing dispatch entries and returns on EOF; the help menu returns instead of opening another main menu. Invalid choices and operation failures are visible. The entry point no longer initializes global session data, prints a banner or changes signal handlers at import time. Ten synthetic tests cover generic navigation and startup/exit behavior without invoking lookup providers. Existing submenu internals and provider functionality are unchanged. New test results pending at commit time.
