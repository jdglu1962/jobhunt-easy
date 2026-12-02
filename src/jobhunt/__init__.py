"""jobHunt — a job search you run on your own computer.

This edition keeps the original MIT-licensed project
(https://github.com/xcarolan/jobhunt) and replaces PostgreSQL with a local
SQLite file so it can open from a double-click.

  1. Direct-ATS ingestion — poll public Greenhouse, Lever, Ashby and Workday
     feeds, then flag new, closed and reposted roles.
  2. Matching — score open roles against your titles and skills, and draft a
     referral note you send yourself. Nothing is contacted automatically.
"""

__version__ = "1.0.0"
