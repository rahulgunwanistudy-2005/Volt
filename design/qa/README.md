# Visual QA

The landing, statement audit and decision card were exercised at 1440 and 390 px in light and dark themes. The first desktop decision capture scrolled the recommendation out of view. The final capture shows the full decision, and on mobile the comparison now appears between the card index and the brief. The onboarding flow also exposed a reactive loop in the editor. The fixed flow was re-run with a fictional uploaded statement.

Use `python tests/browser.py` with the compiled app and API served on port 8027 to reproduce these screenshots. The GIF is a 30-second sequence of browser captures.

Lighthouse 13.9.0 mobile defaults, production local build, December 18, 2026:

| Screen | Performance | Accessibility |
| --- | ---: | ---: |
| Landing | 98 | 100 |
| Stack audit upload entry | 92 | 100 |

The five-second comprehension test still needs a human participant.
