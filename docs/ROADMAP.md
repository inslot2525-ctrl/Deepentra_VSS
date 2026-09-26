*AVLOKAN SETU: BuildFest Roadmap (26 Sep)*
Team FORT: Aditya (backend) · Om (frontend) · Ayush (AI)
Idea: paper register + Marathi voice → evidence-backed support conversations. NO score, mentor decides.

*MUST (demo spine)*
1. Evidence flags (4 rules + evidence card)
2. Register Lens (photo of a Marathi register → rows; unsure cells go to the mentor)
3. Look-alike Journeys (similar past students + what helped)
4. Ask Avlokan (Marathi/English answers with clickable receipts)
5. Fact-checked Review Pack (code removes wrong sentences)

*SHOULD:* Student Self-Check + Perception Gap · Next-Month Target · Mentor Meeting Card · Voice notes · Effect Ledger
*STRETCH:* Fairness & Tone Guard
*CUT ORDER:* Tone/Fairness → Voice → Self-Check → Effect Ledger

*P0 Tonight*
• Aditya: repo + CLAUDE.md + PLAN; seed draft
• Om: Vite shell
• Ayush: 2 Gemini keys; register photos; voice clip
✅ Gate: everyone runs hello-world

*P1 10:00–11:00 Foundation*
• Aditya: FastAPI + models + seed (hero S012)
• Om: routing + mock JSON
• Ayush: gemini.py (cache, DEMO_MODE)
✅ Gate: /students/S012/journey works; UI renders the mock

*P2 11:00–12:45 Core loop*
• Aditya: flags + /journey
• Om: Overview + Journey charts + evidence cards
• Ayush: Register Lens
✅ Gate: click a flag → evidence; photo → rows

*Lunch 12:45–13:15:* commit + push

*P3 13:15–14:45 Signature AI I*
• Aditya: look-alikes
• Om: confirm grid + look-alike panel
• Ayush: Review Pack + fact-check
✅ Gate: look-alikes shown; ✓ and one removed sentence

*P4 14:45–16:15 Signature AI II*
• Aditya: effect ledger, targets, self-check API
• Om: Ask chat + Meeting Card print
• Ayush: Ask Avlokan + receipt verifier; self-check tags
✅ Gate: Marathi answer with receipts; card prints

*P5 16:15–17:00 Extras*
• Om: gap view + Insights
• Ayush: voice notes (tone guard if there's time)
🛑 *17:00 FEATURE FREEZE*

*P6 17:00–17:45 Proof*
• eval.py precision/recall
• 20-student timing test
• Pre-warm caches, DEMO_MODE on, backup video
✅ Gate: runs fully offline

*P7 17:45+ Pitch*
• Rehearse 3 times
• Update deck numbers, Team ID, logo

*Rules*
• 5-min stand-up + push at every gate
• 20 min late on a gate → cut it
• Don't edit other folders without telling the owner
• Update HANDOFF.md at the end of every block
