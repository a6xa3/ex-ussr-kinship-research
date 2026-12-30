# Forced removal to Germany: Arolsen Archives and civil registers

Use for people taken from the USSR to Germany in WWII, camp prisoners and postwar displaced persons. Personal examples are fictional. The [#69 contributor](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/69) describes individual searches. Verify the interface, access and coverage for the material you need.

## 1. Names, indexes and dates

- The contributor found swapped given names and surnames, truncation and phonetic spellings in some cards and indexes. For Анна Сидоренко try `Sidorenko, Anna`, and, where reversal is plausible, `Anna, Sidor`. When the practice is documented, look under the given-name initial as well. German lists vary.
- Select plausible given, family and maiden names under sections 3–4 of `ex-ussr-locale-guide.md`. Endings `-ow`/`-owa`, `tsch`/`sch` and forms such as `Anna`/`Anja` are search hypotheses. An exhaustive table or sweep is unnecessary.
- Check a distorted place-name against dates, relatives and circumstances such as transport, camp and employer. Similar sounds or adjacent list entries alone are insufficient. See section 1 of `ex-ussr-locale-guide.md`.
- Date order may differ between interface and record. Read `03/04/1925` as March 4 only when MM/DD/YYYY is established. Otherwise keep the ambiguity until checking the locale and scan. Save the original form separately from the supported reading.
- Log the forms and index letters actually checked in `search-log.csv` as the limits of coverage.

## 2. Arolsen Archives

The [online collections](https://collections.arolsen-archives.org/en/search) contain registration cards, camp and labor records, name lists and postwar lists. Use available tools. An empty HTML shell neither establishes that results loaded nor that records are absent.

- For an ambiguous empty result, verify loading under `search-result-validation.md`. Use a control query when malfunction is suspected. Avoid attributing an empty result to overload without evidence.
- The contributor found that pairing a given name with a surname or its stem helped find reversed forms. Overly broad queries sometimes returned little of use. Check current field behavior and narrow based on known details.
- One person may have multiple records and copies of lists bearing different annotations. Save useful versions and their differences in the existing registers. Copies remain dependent (`evidence-protocol.md`).
- The [full archive extends beyond the online collections](https://arolsen-archives.org/en/archive/research/). Use the [official inquiry form](https://arolsen-archives.org/en/archive/inquiry/) for missing records. On 28.10.2026 the service described its work as free with rare exceptions agreed in advance. Verify current conditions and timing for the particular request. Use `correspondence.md` for preparation and authorized sending, and continue elsewhere while waiting.

**Беженцы и перемещённые лица 1944–1951 годов.** Arolsen нужен не только для угнанных. Человек, который исчезает из прибалтийских или советских записей в 1944 году, может найтись в послевоенных списках. В одном деле брат городской учительницы, которого местные источники теряли в 1940–1941 годах, оказался в карточках Центрального именного указателя (серия 3.1.1.1), в списках иностранцев французской зоны (2.1.x), в серии Верховного комиссариата Франции (2.3.3) и в эмиграционных списках 1951 года с судном и страной назначения (3.1.3.2). Поиск работает как нечёткий полнотекстовый: местная, немецкая и английская формы фамилии (с диакритикой и без, с `h`) дают разные выдачи, а имя и место рождения встречаются в нескольких написаниях. Поэтому ищите сочетания «имя фамилия» и «фамилия место рождения» в немецкой и местной форме и читайте имя и дату каждой строки. Строки эмиграционных списков часто без даты рождения: к человеку их привязывают по образу, судну и стране назначения. Строки индекса и заголовки страниц документа (шифр, путь серии, даты создания) видны и без согласия в окне «Declaration of consent». Образы и панели индексированных данных требуют согласия, его даёт пользователь; в отчёте отметьте, что прочитано без него.

**Кто был в одном списке.** Каждая строка выдачи несёт идентификатор списка или папки (поле `DescId` во внутреннем ответе сайта). Сгруппируйте строки человека по нему и выпишите всех однофамильцев с тем же идентификатором: так проверяется «семья в одном списке» без открытия образов. В одном деле две строки с той же фамилией, похожие на жену и спутника, оказались в списке другого мужчины.

**Выгрузка выдачи скриптом.** Внутренние вызовы сайта (построение запроса, затем счётчик и список до 1000 строк за вызов) работали только из открытой страницы коллекций и с передачей cookies (`credentials:'include'`). Запрос из отдельного клиента с новой сессией давал 0, а вызов со страницы без cookies — десятки миллионов совпадений и пустой список. Такой счётчик означает запрос, не привязанный к сессии, а не «слишком широкий поиск». Ложные нули давали и параметры, которых интерфейс не посылает (`synSearch=false` при `true` в самом интерфейсе), и сортировка по любым полям, кроме фамилии и имени. Расхождение числа строк и уникальных идентификаторов проверяйте второй сортировкой (`search-result-validation.md`, «Строки и уникальные записи при постраничной выгрузке»): в одном деле оно оказалось повторами одного документа, а не пропусками. Нуль скрипта проверяйте известной записью, найденной в интерфейсе, тем же путём.

## 3. German civil registers (Personenstandsregister)

- Identify the Standesamt for the event location and the current custodian of the volume, such as a municipal or state archive. Transfers, survival and access vary by place, year and volume. A missing digital copy does not establish loss.
- A death entry may give date, place and cause of death, birthplace and parents. Inspect the document and informant. Registration, field completeness and accuracy are not assured.
- In Hesse start with the [official Personenstandsunterlagen page](https://landesarchiv.hessen.de/personenstandsunterlagen) and [archive guide](https://landesarchiv.hessen.de/ueber-uns/personenstandsarchiv-hessen/recherche-digitalisierte-personenstandsnebenregister). [Arcinsys Hessen](https://arcinsys.hessen.de) links to digitized duplicate registers in LAGIS. A missing thumbnail may indicate lack of digitization or permission for online publication. Establish the volume's coverage. Official descriptions were read on 28.10.2026. A direct visit to the new `lagis.hessen.de` module returned HTTP 500 and image access was unconfirmed. Consult other states' own archive websites.
- Find the relevant volume's alphabetical index and its coverage. Open numbered entries. Check the given-name initial when reversal is plausible. Missing or partial indexes can justify targeted reading without requiring every page.
- The contributor observed separate volumes for air-raid deaths (`Fliegerangriff`) and special institutional registers. If the main series excludes the event, check descriptions of related series. Their existence varies.
- Bound negative findings to the city, period, volume and portion checked under `evidence-protocol.md`.

## 4. Local German sources

Choose by place of work, detention or death:

- Stadtarchiv and state archive: foreign-worker lists by employer, postwar registration lists, hospital records and forced-labor finding aids. Later compensation correspondence may contain private data. Apply access and privacy rules.
- Memorial of the former camp or institution: transport and admission lists and reference material.
- Employer or successor organization: establish whether a fonds survives, its custodian, search conditions and possible fees.
- Local historical publications or initiatives: follow leads and archival references back to records. For burials use `source-strategy.md` and `seed-sources.md`.

Choose the correspondence channel and language under `correspondence.md`. Verify institutional terms before stating timing or cost.

## 5. Records at the place of removal and identity checks

- Look for lists of those taken and those who returned among Extraordinary State Commission (ЧГК) materials at ГАРФ and the regional archive of the place of removal. Check inventories for contents and access.
  For Belarus, also check [regional ЧГК reports](regional-source-routes.md#belarusian-memorial-books-and-wartime-losses). Record whether a list names people taken away, those who returned or those still missing on the reporting date. Absence from a return list alone does not establish death.
- Consider occupation authorities' fonds, including ф. 3206 ЦДАВО and district or municipal administrations in regional archives (`seed-sources.md`). A contributor found name lists of people who departed or were sent to Germany. Use the document and context to establish why the list was made, circumstances of departure and area covered. Bound negative results to the population actually checked.
- For repatriates' filtration files see the captivity, forced removal, Ostarbeiter and filtration section of `source-strategy.md`. Check access rights and custodian requirements for the actual file.
- A German record and a Soviet list can help test identity. Country of custody alone cannot establish independence. Trace the particular information under `evidence-protocol.md`.
- Distinguish candidates through dates, places, relatives and circumstances, keeping contradictions visible. Reversed names are a search hypothesis. Counting matching fields cannot replace identity resolution. Keep rejected entries with reasons so you can avoid repeating checks without new grounds.
