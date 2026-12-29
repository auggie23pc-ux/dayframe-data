# zipday-data

The Zipday app downloads `<city>.json` when it opens. Change `updated` (UTC) with every edit, or phones will ignore it.

## What goes in
A place gets in for one of three reasons: people recommend it on RedNote or TikTok, a restaurant has over 1,000 Google reviews, or it is famous enough that visitors ask for it by name. Hours come from the place itself or the city's tourist office.

`fame` is set by hand: 3 is a place people plan the day around, 2 is well known, empty is everything else. The planner gives it extra weight, so a famous café wins from one that is only closer.
