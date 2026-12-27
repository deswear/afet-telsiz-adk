# Offline assembly areas

`python build_shelter_catalog.py <assembly-points.geojson>` writes `shelters_istanbul.json` here:
3,124 Istanbul assembly areas used when BigQuery is off or fails. Without the file, the code falls
back to 12 checked parks.

The file is git-ignored on purpose:

- **Origin:** AFAD records shown in the e-Devlet assembly area lookup, collected by volunteers
  ([RKursatV](https://github.com/RKursatV/afad-toplanma-alani-acik-veri), no licence;
  [geogow](https://github.com/Ilyas-jpg/geogow), AGPL-3.0) and merged by
  [himmetaga/turkiye-afet-haritasi](https://github.com/himmetaga/turkiye-afet-haritasi) (MIT).
- **Licence:** AFAD publishes no open-data licence for these records, so the MIT licence of the last
  copy does not settle whether they may be republished here.
- **Not in the source:** capacity (we estimate one person per 2.5 m²) and wheelchair access (shown as
  unknown, never as accessible).

`gcloud run deploy --source` skips git-ignored files. To ship the file in the image, deploy with a
`.gcloudignore` that does not list it.
