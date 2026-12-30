# zipday-data

The Zipday app downloads `<city>.json` when it opens. Change `updated` (UTC) with every edit, or phones will ignore it.

## What goes in
A place gets in for one of three reasons: people recommend it on RedNote or TikTok, a restaurant is busy with guests and well reviewed, or it is famous enough that visitors ask for it by name. Hours come from the place itself or the city's tourist office.

`fame` is set by hand: 3 is a place people plan the day around, 2 is well known, empty is everything else. The planner gives it extra weight, so a famous café wins from one that is only closer.

`pop` says how well known a place is: 3 the city is known for it, 2 a favourite, 1 many people go. It is our own judgement from `fame`, recommendations and how busy the place is. Counts from other apps are never written here.

A restaurant gets 3 when it is among the busiest of its city, well rated, and also named by the MICHELIN Guide, RedNote, TikTok or the press. The bar is higher in a big city, and of two branches of one house only one gets it. About four to eight per city, or the button loses its meaning. Look at the reviews again whenever a city is updated.

## Adding a city
1. An entry in `cities.json`: money, fares, starting points, stations, taxi rates and the ticket page. Names in other languages go into `text`. Change `updated`.
2. `<city>.json` with the places.
3. Four pictures in `art`: `<city>-sky.webp`, `-back`, `-tower` and `-flat`, and the folder's address in `art`.

The app shows the city the next time it opens. No new version is needed.

## Checks
`python3 check.py` finds missing fields, impossible hours, days with too little to eat or see, and texts without a translation. On GitHub it also opens every link and looks up every photo.
