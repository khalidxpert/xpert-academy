# Xpert Academy

An online course marketplace by XpertCreation, for the Pi Network ecosystem — like Udemy. Instructors publish courses, students enroll and learn at their own pace, paid in Pi.

**Status: working beta, Testnet.**

## What this does today

| Capability | Status |
|---|---|
| Instructors create courses (category, level, description, price or free) | ✅ Working |
| Add lessons - video link, text notes, free preview flag | ✅ Working |
| Browse courses - search, category, personalized ranking | ✅ Working |
| Enroll - free courses instantly, paid courses via real Pi payment | ✅ Working |
| Lesson-by-lesson progress tracking with a completion percentage | ✅ Working |
| 5% platform commission on paid enrollments | ✅ Working |
| Course boost / pin-to-top (paid, 7 days) | ✅ Working |
| Reviews (enrolled students only) | ✅ Working |
| Instructor wallet - balance, ledger, manual withdrawal requests | ✅ Working |
| Automatic Pi payout to instructors (App-to-User payments) | ❌ Not built — same Mainnet limitation as the rest of this ecosystem |

## How it works

1. An instructor creates a course and adds lessons - at least one marked as a free preview.
2. Students browse, watch previews, and enroll - free instantly, or pay in Pi for paid courses.
3. Students mark lessons complete as they go; the course tracks a running completion percentage.
4. The platform takes 5% commission on paid enrollments — instructors see 95% net in their wallet.
5. Instructors request withdrawals with their Pi wallet address; an admin sends it manually.

## Fees

Free courses stay free. Paid courses: students pay exactly the listed price, platform takes 5% when enrollment is paid.

## Known limitations

- No quizzes, assignments, or certificates of completion yet - progress is lesson-completion based only.
- No video hosting built in - lessons link to externally-hosted video (e.g. XpertTube or any URL).
- Automatic A2U payouts aren't built, pending Pi Network Mainnet support.

## Repository layout

```
backend/academy/    Django app - models, views, urls, admin, migrations
frontend/            React component - AcademyApp
```

## License

MIT — see `LICENSE`.
