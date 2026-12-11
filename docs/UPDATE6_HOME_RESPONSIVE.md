# Update 6 HOME and responsive pass

Baseline af126a2, UX review 0d2323b (research/update6). The owner observed LAB r12c startup, new career and HOME on iPhone Safari. That was a partial real-device check of the older published build.

HOME now sequences next goal, preparation summary, and a single progression section. The expandable preparation section retains club training, mentor sessions, research and rest. It shows the selected mentor and the largest current skill gap as a focus candidate. A mentor replaces the club training policy and remains selected while a timed rest pauses it. Setting a plan or scheduling rest does not advance a day; normal engine actions consume the booked time. Unsigned careers retain their preparation choices. The offseason presents next-year choices and blocks progression while a decision is outstanding; retired careers have no HOME progress button.

Short and long intervals share the same optional promotion/injury stop. Market decisions and season/offseason choices still stop even if the optional switch is off. Existing delegation remains a separate, explicit contract preference. The switch defaults to on when a page is started; career training and rest remain save state.

All seven tabs remain visible in a two-row mobile navigation where needed. File inputs fit their container. Table overflow is local. Dialogs share viewport constraints. Displayed league labels and yen are localized; the existing numbered clubs are retained because there is no club-name catalog in these assets.

The Chromium responsive test opens all 7 tabs at 320, 375, 390, 430, 768, 1280 and 1920 pixels. It checks that navigation buttons remain in viewport and document width does not overflow, then checks preparation persistence and duplicate advance. The engine regressions cover policy exclusivity, assistive mentor summaries, rest scheduling without fatigue or calendar changes, rest decrement on progress, and mandatory stops with the optional setting off. Real-device follow-up remains a release gate.

No numerical model changes, main merge or release deployment. See subsequent performance notes for compressed save validation and timing.

## Long-save optimization

Normal durable actions now fetch the raw rollback record. A locally committed or previously validated gzip record can skip redundant decompression and parsing **only** when every byte matches the persisted record. Unfamiliar records are decoded and validated before the worker mutates state. On write failure, the raw before-image is decoded to restore the worker, and IndexedDB retains its previous contents. Lossless format and external backup formats are unchanged. Tests cover cache hits, other-tab changes, corrupt bytes and failed writes.

The action trace now records IndexedDB read, verification/decode, worker compute plus Python state encoding, UI JSON decode inside the worker, snapshot conversion, save encoding, compression, IndexedDB write and UI render. CPU computation and Python's internal normalization/serialization remain combined; worker round-trip also captures queue/transfer overhead. No intermediate rendering or saving is introduced inside automatic progression.
