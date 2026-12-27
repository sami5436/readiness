# Deployment

The live site is [readiness-eosin.vercel.app](https://readiness-eosin.vercel.app).

```mermaid
flowchart LR
    browser["Browser"] --> vercel{"Vercel"}
    vercel -->|"/api/..."| api["Python API"]
    vercel -->|"everything else"| web["Web app files"]
    api -->|"limited login"| neon[("Neon Postgres")]
    laptop["Pipeline, run by hand"] -->|"owner login"| neon
```

`vercel.json` holds the routing. One address serves both parts, so the browser never has to call a second site.

## Two database logins

| Login | Used by | What it can do |
| --- | --- | --- |
| Owner | The pipeline | Everything |
| `readiness_api` | The live API | Read everything, add and remove only what people do in the app |

`db/api_role.sql` creates the second one. A bug in the API cannot change or delete the squadron's records, because Postgres refuses.

Neither password is in this repository. The live API reads its connection string from a Vercel environment variable.

## Release a change

```sh
vercel deploy --prod
```

A release does not run the pipeline. To load new data, or to apply a new file in `db/migrations/`, run the pipeline with the owner login first:

```sh
DATABASE_URL="$OWNER_URL" make run
```

## Link previews

When someone sends the link in iMessage, the preview comes from the `og:` tags in `web/index.html` and the picture `web/public/og.png`. The tags use full addresses, because a preview does not know which site a relative address belongs to. If the site moves to another address, change them.
