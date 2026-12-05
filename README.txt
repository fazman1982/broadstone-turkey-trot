BROADSTONE CHRISTMAS TURKEY TROT — SHARED COMPETITION

Quick start on a computer (Python 3.9+):
1. Extract all files into a folder. Open a terminal in that folder.
2. Run python server.py (or python3 server.py). The terminal prints the admin PIN.
3. Open http://localhost:8000. Unlock the organiser dashboard using that PIN.
4. Set event date, capacity, enabled awards, and open registration; save settings.
5. Once hosted on a reachable URL, copy the registration link and share it with players.
6. Refresh registrations, approve and correct final playing handicaps, or add players yourself.
7. Generate fourballs (approved players must be a multiple of four), optionally swap players, set tee times, then publish. Give each nominated scorer their own private scoring link.
8. Scorers enter gross strokes or X (pickup), saving all four scores per hole. Leaderboards refresh every 3 seconds. For longest drive, enter qualifying fairway drive distance in yards on hole 2; for nearest pin, enter distance in metres from hole 8, green in one. No qualifying entry = blank. Save each measurement separately.
9. Reveal mystery hole and Secret Santa at prize-giving; finalise after all players' 18 holes are entered. Export CSV. Admin can correct scores and reopen scoring.

HOSTING REQUIRED FOR PHONES ON THE COURSE
This is an undeployed app package, not a public link. On the same Wi-Fi, phones can reach your computer at its local network address if the firewall permits. For phones using mobile data, deploy to a reachable HTTPS server with persistent disk. Set a strong BROADSTONE_ADMIN_PIN environment variable and EVENT_DB to a persistent private path. Default port is 8000; PORT can override. A single server process is recommended. Protect access with an event-private gateway if possible; the registration page and approved player names/handicaps and leaderboard are readable by anyone with access to the host. Group scoring links are secret bearer credentials. Do not publish them. The prototype has no email verification, rate limiting, or account recovery. Use HTTPS, access controls, and back up event.json. Do not expose the raw HTTP server directly to the public internet. No offline submission queue: retain scores on a paper scorecard if connection drops. Admin PIN is generated on startup unless configured. The package includes no real participant data.

RULES
Men's yellow tees, 6,097 yards, par 70, retained from the Broadstone competition scorecard dated 31 March 2026: https://www.broadstonegolfclub.com/viewround.php?roundid=52144 . Confirm winter scorecard and hole arrangements with the club before play. Enter final whole-number playing handicaps (plus handicaps as +2 etc.); no automatic WHS allowance. Team scores count best 2 net Stableford per completed hole; all four entries required. Individual net Stableford, exact 3-point net birdies, exact 4-point net eagles. The 14 prizes also include back nine, counting positive score credits (ties fractionally shared), back-nine improvement, longest 2+ streak, most blanks, wooden spoon, measured drive and nearest pin, random mystery hole and Secret Santa. Secret Santa requires at least 2 groups. All ties shared, with any prize tie-break left to organiser. Mystery and pairings are hidden publicly until revealed. Main team/individual/birdie leaderboards are always visible, enabled award toggles control the prize board. No WHS submission.

VALIDATION
API test: eight registrations, approval, balanced draw, hidden pair/mystery fields, publication, 36 group-hole submissions, drive/nearest-pin measurements, finalisation passed. JavaScript syntax and Python compilation passed. Full browser end-to-end test was blocked by the environment's browser networking restriction; test on your own phone/computer before the competition.
