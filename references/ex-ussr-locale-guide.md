# Locality guide for the former USSR, the Soviet Union and the Russian Empire

Use for historical boundaries, multilingual names, changes of script, calendars and archival jurisdiction.

## 1. Jurisdiction at the event date

Present-day borders do not determine custody of an old record. For each event, record:

1. Date or known range.
2. Historical state.
3. Administrative hierarchy on that date.
4. Religious or civil registration authority.
5. Present-day territory and likely successor archive.

Check administrative levels such as губерния, область, край, уезд, округ, волость, район, сельсовет, приход (parish), благочиние (deanery), воеводство, повет and district or municipal ЗАГС. If a district is missing on a modern map, check a directory for the record date. It may have been renamed or abolished. Current absence cannot establish scribal error. Keep possible corruption of the name as a hypothesis.

If place, period or parish is ambiguous, pursue several justified catalog routes and neighboring localities. Refine the jurisdiction as records emerge without waiting for a complete hierarchy.

Disambiguate homonymous villages by neighboring places, parish, river, railway station, district and coordinates together. Neighboring settlements may share a second name marked «тож» (“also”). Compare available population counts, composition and settlement origins. Compare social estate as recorded in documents of the relevant period.

### Place and parish at the event date

If a family birthplace conflicts with documents, check when the settlement arose and its earlier names in historical settlement lists, administrative directories and local publications of known provenance. A late official foundation date might reflect renaming or a new status. Absence from one list cannot exclude a settlement. Distinguish birthplace from residence.

Track household continuity, settlement identity and parish affiliation as three separate claims. Children of the same mother recorded under two place names may reflect a move or a change of parish. Look for both settlements on one dated survey sheet or in distinct entries of the same directory. Check each participant's role and place at the event date. A later map showing both places challenges a simple renaming story but cannot establish earlier boundaries.

Select nearby parishes from historical maps and catalogs of the relevant denomination. Modern coordinates or a radius such as 20–30 km can suggest candidates. They cannot establish the historical parish or bound the search. Check adjacent districts and other archives. An empty index at one archive cannot exclude books elsewhere.

[GeoNames](https://www.geonames.org/about.html) provides coordinates and name variants, draws on multiple sources including NGA, and accepts community edits. Treat it as a class C geographic lead. Verify entry provenance and the place's existence in the target year from historical sources. For illegible places in military records, compare a relevant sample of records from the same recruitment office with a historical list. There is no need to download all conscripts.

### Checking places with Wikidata

Use [Wikidata](https://www.wikidata.org/wiki/Wikidata:Data_access) as another geographic lead where useful. Search plausible forms and compare object type, coordinates, neighbors and jurisdiction at the relevant date. Use ordinary search or `wbsearchentities` and `wbgetentities` in the [Wikibase API](https://www.mediawiki.org/wiki/Wikibase/API) for targeted lookups. For redirects, keep the final link and the old QID if needed for reproducibility.

Record the useful QID and link, original spelling and distinguishing features in the existing search log. Leave a material discrepancy unresolved and handle access failures under `search-result-validation.md`. Establish historical jurisdiction and parish from dated sources in the previous section. Trace the Wikidata claim's source before counting it as independent of the same map or directory.

### Distorted or unidentified place names

When a name is missing from directories, maps and inventories, sounding similar is insufficient to identify a village. Compare several records:

1. **Keep the string as written** and inspect the image. Distinguish an original phonetic spelling or scribal error (“так в оригинале”) from a later indexer's misreading or OCR error. These call for different searches.
2. **Compare relevant records from the same unit.** Select available cards, lists or parish records from the same governorate and district, and the same volost when known, e.g. namesakes or fellow service members. Log useful spellings with record links. There is no need to collect all results for the volost. For GWAR cards use `scripts/gwar.py places` (see `ww1-search.md`, comparing place spellings).
3. **Compare with a place list for the unit.** Use parish book inventories listing affiliated villages, governorate settlement lists, volost directories and historical maps. A candidate must have existed in that unit on the document date.
4. **Explain the discrepancy with specific scribal mechanisms.** Consider phonetic spelling (voicing, missing or added vowels, unstressed о written as а), visually similar handwriting (т/п/н, и/н, ш/щ, dotted abbreviations), Russification (a Romanian or Polish saint's name in a place name), changed suffixes (-овка/-евка/-ицы/-ены/-ешты/-ауцы), case or agreement endings (-ова/-ина after «деревни» or «дер.» for a listed -ово/-ино or -ов/-ин), dropped prefixes (Слобода-, Ново-, Старо-) or abbreviation. Show which changes support the candidate. Avoid invented substitutions to fit a similar name. For vowel and ending changes, filter the period place list by a short start of the stem and try both о and а, e.g. «деревни Барсукова» (illustrative) for a listed Борсуково.
5. **Look for convergent spellings.** Several independently recorded variants from one volost that differ in different ways but point to one listed place are strong evidence. One form that resembles several villages is weak. Keep all candidates.
6. **Assess independence under `evidence-protocol.md`.** Cards derived from one list may repeat one reading even for different people. Person or URL counts cannot establish independence.
7. **Verify the candidate in a record.** The place identification remains hypothetical until the person or family is found in the candidate's parish register, revision list or family list. Limit a negative result to that candidate.

Keep the documentary spelling (`as_written`) and the interpretation with rationale and status separately in the registers. Track variants and checked candidates in the search log. Illustrative example: a card reads «Новоберезицы», absent from directories. Other cards from the same volost give «Новобережка», «Новоберезка» and «Ново-Березовка», converging on «Новоберёзовка» in the district's parish inventory. Check its parish registers and retain the similar village in another volost as an alternative.

## 2. Geographic scope

“Ex-USSR” covers all former union republics and territories that at the relevant time could have belonged to the Russian Empire, USSR, neighboring states or occupation administrations:

- Russia;
- Ukraine;
- Belarus;
- Moldova;
- Estonia, Latvia and Lithuania;
- Georgia, Armenia and Azerbaijan;
- Kazakhstan, Kyrgyzstan, Tajikistan, Turkmenistan and Uzbekistan.

For border families, consider Poland, Finland, Romania, Germany/Prussia, Austria-Hungary, the Ottoman Empire and other historical jurisdictions when there is a factual connection. For Galicia and Bukovina see `references/habsburg-galicia-bukovina.md`. For Bessarabia, Moldova, the Moldavian ASSR and Transnistrian districts of Podolia and Kherson governorates see `references/bessarabia-moldova.md`. For Chechen families and the 1944 deportation, including renamed villages, names and special settlements, see `references/chechnya-deportation.md`.

## 3. Preserve original names and derive variants separately

For each name form keep:

- `as_written`, the exact source string;
- `normalized`, the research form;
- language and script;
- the rule or reason for the variant;
- confidence.

### Common sources of variants

- Pre-reform Russian spelling and final hard signs.
- Russian, Ukrainian, Belarusian and Polish forms of a Christian name. In western Belarus try locally plausible forms such as Józef / Язэп / Иосиф / Осип or Szymon / Сымон / Семён. Compare nearby entries before trying a surname with or without `-ук`. Check the column and full phrase before treating an ending like `-овна` as part of a surname. A patronymic and a surname variant have different meanings. Neither identifies a person alone.
- German, Yiddish/Hebrew, Armenian, Georgian, Romanian, Baltic or Turkic forms.
- русификация или обратная локализация имени и фамилии, в том числе русский суффикс на местной основе (Ткач → Ткачёв): в местных записях искать и основу без суффикса;
- Full, abbreviated, colloquial or omitted patronymic.
- Gendered surname endings. Where justified try «-ских» / «-ский/-ская», reported by the author of [#92](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/92) on 30.10.2026. A shared stem cannot establish identity or migration direction.
- Double surnames, birth surnames, or surnames from a stepfather or husband.
- Alternating surnames across acts without «он же» (also known as). If indicated, try surnames appropriate to the target event. A marriage and the children's records may use different forms. Keep each with its source. Select useful variants for each event rather than exhausting the set. A mother or wife's known surnames and her parents' details can help find a couple. Her birth surname may also vary. Resolve identity from multiple distinguishing features (`evidence-protocol.md`, identity resolution). A common village surname, shared household number or baptismal sponsors alone cannot establish one family. For Geneteka see `source-strategy.md`, Geneteka section.
- Household names, diminutives and pseudonyms.
- Scribal, OCR and later indexing errors.
- Changes between Arabic, Latin and Cyrillic scripts in certain republics.
- Without a stable surname, check if an index placed the father's name in the surname field or used «Имя Имя-отца» or «Имя-отца-оглу». This may help with Crimean Tatar records. Establish the form from the entry, without assuming ethnicity. Link a later surname or different renditions of a name only as hypotheses.
- If an apparent patronymic conflicts with the father's established name but other evidence links the record to the family, consider a hereditary byname derived from an ancestor's name or nickname. Compare the father, grandfather and other relatives' records. Preserve `as_written` and separate candidates. Agreement with the grandfather's name alone is a lead. Check distinguishing household and marriage details and other explanations under `evidence-protocol.md`, identity resolution.
- When comparing nineteenth-century revisions with the 1920 census for Bashkir settlements in Ufa and Orenburg governorates, a contributor used the stem of a later surname as a given-name search variant in earlier records. Compare household composition, dates and place. Keep the surname derivation hypothetical until verified. The same spelling may be a surname, patronymic or settlement. Use column and context to establish its role. [Contributor's observation in #162](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/162).
- Different Latin transliteration systems.

If a birth or baptism name conflicts with later records, preserve each form and its source. The author of [#304](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/304) reported such a discrepancy in one case. Check variants supported by documents or linguistic context, including a component of a compound name where it might have been used independently. A proposed name translation or patronymic selects a search hypothesis. Verify identity against dates, places, parents and other relatives. Keep namesakes, misreading, scribal error and name change as alternatives under `evidence-protocol.md`. A name alone cannot establish ethnicity or denomination.

При обоснованной версии о разных формах имени родителя учитывайте также возможные отчества детей от каждой формы. Выбирайте полезные сочетания для конкретного запроса и сохраняйте исходные написания; полный перебор не обязателен. Связь форм имени и производного отчества остаётся поисковой гипотезой до проверки личности по документам. По наблюдению в одном деле один и тот же человек записан традиционной формой еврейского имени в довоенных местных документах, на надгробии и в одной кладбищенской базе, а русским соответствием — в советских военных документах, газетных объявлениях и копии муниципального кладбищенского реестра; даже записи одного кладбища дали разные формы, а отчество его ребёнка образовано от русской. Проверяйте обе основы и для самого человека, и для отчеств его детей. Известные пары (например, Гирш ↔ Григорий, Лейзер ↔ Лазарь, Мойше ↔ Моисей) используйте как поисковые гипотезы и сверяйте по справочнику ниже. Редкое отчество от неустановленного имени отца бывает записано в разных документах с разными гласными; перебирайте такие варианты как гипотезы и не выводите из них имя отца. Для еврейских имён можно использовать [JewishGen Given Names Data Bases](https://www.jewishgen.org/databases/givennames/) как справочник региональных вариантов. Его вводное описание и [таблица проработки](https://www.jewishgen.org/databases/givennames/status.htm), прочитанные 23.11.2026, описывают неодинаковое региональное наполнение; таблица датирована 2003 годом и не устанавливает нынешней полноты. Словарное соответствие само по себе не подтверждает связь людей.

### Латышские и литовские фамилии

- **Пол и брак.** Латышская фамилия согласуется с полом: мужским -s, -is, -š соответствуют женские -a, -e (Ozols — Ozola, Lācis — Lāce, Kalniņš — Kalniņa). Литовская различает и брак: у мужчин -as, -is, -ys, -us, у замужних -ienė (Kazlauskas — Kazlauskienė), у незамужних -aitė, -ytė, -utė, -ūtė (Kazlauskaitė). Женская форма не годится как ключ для отца и братьев: выведите мужскую и ищите обе.
- **Фамилии общего рода.** Часть латышских фамилий на -a, -e мужчины носят без изменения (Roze, Liepa), а у других такая форма — женская пара к мужской на -s, -is. По наблюдению в одном деле, мужчины с одной фамилией на -e записаны так в указателе паспортов 1918–1940 годов, в списке депортированных 1949 года и в кладбищенской базе, а один из них (совпали дата рождения, отчество и места) значится в том же указателе паспортов и под мужской формой на -s. Мужскую запись на -a, -e не отбрасывайте как ошибку и для мужчины ищите обе формы; связь форм у разных людей остаётся гипотезой до записи, где один человек назван обеими.
- **Иноязычные фамилии.** Русские, немецкие, еврейские и польские фамилии в латышских документах получают те же окончания и латышскую орфографию: Schmidt/Шмидт → Šmits, у женщины Šmite; Иванов → Ivanovs, Ivanova. Латышская форма может принадлежать семье нелатышского происхождения, а русскоязычная советская запись той же семьи — нести исходную форму. Обратную передачу (Šmite → Шмит, Шмите, Шмидт) ведите как поисковые гипотезы.
- **Диакритика.** Долгие гласные (ā, ē, ī, ū), смягчённые согласные (ļ, ņ, ķ, ģ) и буквы с гачеком (š, ž, č) различают написания; русские «ль», «нь» передаются через ļ, ņ (Ильин → Iļjins). Одни базы ищут точно и не находят запись без нужного знака, другие — нечётко и подмешивают похожие фамилии. Перед выводом об отсутствии проверьте режим базы контрольным запросом (`search-result-validation.md`) и ищите формы со знаками и без них. Готовое латышское написание удобно взять из уже найденной записи: в карточке cemety.lv оно стоит в заголовке, другие написания бывают в поле «Arī pieminēts kā».
- **Форма каждой базы.** База может хранить фамилию в форме своего источника, эпохи и языка, и написание, найденное в одной базе, может отсутствовать в другой. По наблюдению в одном деле, cemety.lv давала фамилию с диакритическим знаком, а указатель паспортов 1918–1940 годов pases.arhivi.lv — только без него, хотя другие фамилии с этим знаком в нём есть; names.lu.lv давала ту же фамилию в немецкой орфографии (`seed-sources.md`), советские документы — в русской форме. В том же деле cemety.lv записала другую фамилию без долгой гласной, с которой её пишет семья, а в указателе паспортов имя Sara встречалось и в форме «Zara (Sara)». Поэтому написание из заголовка cemety.lv считайте одной из поисковых форм и для каждой базы составляйте запрос в формах её источника.
- **Написание со слов пользователя.** Не восстанавливайте латышскую или литовскую форму из кириллической записи, угадывая долгие гласные и смягчённые согласные. Один раз спросите, как фамилия записана в документе (паспорт, свидетельство), и до ответа продолжайте искать обе формы. Если пользователь меняет написание со знаком или без, сохраняйте обе формы как поисковые варианты, пока документ не решит вопрос, и записывайте каждую версию отдельным утверждением. По наблюдению в одном деле, пользователь сначала дважды дал форму без долгой гласной, затем назвал форму с ней, а кладбищенская база записала мужчину с этой фамилией без знака.
- **Падежи в текстах и списках.** Латышские и литовские имена и фамилии склоняются, и в приказе, списке награждённых или выпускников, объявлении они стоят в том падеже, которого требует фраза. Например, «apbalvoju … Ozolu, Ivanu Pētera d.» — винительный падеж от Ozols, Ivans. Точный поиск — фраза в кавычках или база с точным совпадением полей — находит только записанную словоформу, поэтому для него перебирайте все формы и фамилии, и имени:
  - латышские мужские: -s, -a, -am, -u, -ā (Ivans, Ivana, Ivanam, Ivanu); -is, -a, -im, -i (Lācis, Lāča, Lācim, Lāci); -š, -a, -am, -u (Kalniņš, Kalniņa, Kalniņam, Kalniņu). В родительном падеже на -is согласная основы обычно чередуется: c→č, s→š, z→ž, t→š, d→ž, l→ļ, n→ņ, а после p, b, m, v вставляется j (Jānis → Jāņa, Kārlis → Kārļa, Gulbis → Gulbja); r не меняется (Juris → Jura), и есть исключения, поэтому родительный падеж, в том числе имени отца, берите из найденной записи или словаря, а не выводите механически;
  - латышские женские: -a, -as, -ai, -u (Anna, Annas, Annai, Annu); -e, -es, -ei, -i (Lāce, Lāces, Lācei, Lāci);
  - литовские — по своим окончаниям, не по латышской таблице (Kazlauskas, Kazlausko, Kazlauskui, Kazlauską; Kazlauskienė, Kazlauskienės, Kazlauskienei, Kazlauskienę);
  - каждую форму — со смягчённой согласной и без неё (Iļjinu и Iljinu), с долгой гласной и без неё (Lāce и Lace: официальный список мог напечатать фамилию без знака), а также в написаниях, которые встречались у этой семьи (z вместо s, немецкая форма);
  - имена в объявлениях, набранные прописными, распознавание рвёт переносом («ANNA BĒRZI- ŅA»): ищите имя с концом фамилии после вероятного переноса или по коду;
  - если поиск умеет искать без кавычек, запускайте и такой запрос: при проверке periodika.lv 05.12.2026 запрос без кавычек находил и другие падежные формы (вместе с похожими словами, по релевантности), а фраза в кавычках — только записанную форму. По наблюдению в одном деле поиск фразами в кавычках в именительном падеже и по персональному коду не нашёл приказ 1950-х годов о награждении выпускника школы медалью, где имя стояло в винительном падеже; тот же запрос без кавычек его находил (14 результатов против одного), как и запрос в винительном падеже. Выдачу без кавычек просматривайте целиком или по десятилетиям. Русские имена в русскоязычной прессе склоняются так же; формы для поиска — по смыслу фразы («награждён Петров Иван», «семье Петровых», «Петрову»).
- **Латышское отчество.** Официальная латышская запись передаёт отчество именем отца в родительном падеже с «d.» (dēls — сын) или «m.» (meita — дочь): «Ivans Pētera d.» — Иван Петрович, «Anna Jāņa m.» — Анна Яновна. Ищите имя вместе с именем отца в нужных падежах («Ivanu Pētera», «Ivans Pētera», «Annu Pētera»): такое сочетание отсекает однофамильцев и не зависит от искажения фамилии в распознанном тексте. Совпадение имени отца с известным отцом — сильная примета тождества; одно оно его не доказывает.
- **Общая поисковая система рядом с точным поиском архива.** Общие поисковые системы (Google и другие) в запросе без кавычек сами сводят словоформы, варианты написания и транслитерацию и распознают латышское отчество с «d.» (синтаксис запросов и запись в журнал — `source-strategy.md`, раздел 3, «Яндекс и Google в браузере»). Существенный запрос, кроме поиска в самом архиве, повторяйте в общей поисковой системе в нескольких написаниях и формах; найденную страницу открывайте в источнике и читайте по образу. Объяснение формы имени от поисковой системы или её ИИ-обзора сверяйте с грамматикой: такое объяснение может перепутать падеж. Отсутствие в общей поисковой системе ничего не значит: она индексирует не всё. Запускайте поиск в браузере, а не скриптом: при проверке 05.12.2026 скриптовые запросы к поисковикам получали проверку на робота или подставную выдачу. Перед тем как верить пустому ответу, проверьте канал запросом, который заведомо находит известную страницу; в Google выбирайте вкладку веб-результатов (`udm=14`), иначе ИИ-ответ может заменить пустой список. Редкое имя ищите хотя бы в двух системах: по наблюдению в одном деле Google ничего не дал по русскому имени с отчеством, а Bing нашёл сайт истории института с карьерой человека.

- **Старая орфография в межвоенной прессе.** Многие латышские газеты до середины 1930-х годов печатались по старой орфографии готическим шрифтом: долгую гласную передаёт h (ā → ah, ē → eh: Bērziņš → Behrsiņsch), v пишется как w, š и ž — как sch, ie — как ee. OCR к тому же теряет седиль (Ļ → L, ņ → n). В одном деле список награждённых в правительственном вестнике (новая орфография) нашёлся по полной форме имени, а его перепечатка в ежедневной газете — только по инициалу с фамилией в старой форме без седили. Русскоязычные газеты Латвии, Эстонии, Литвы и эмиграции печатали по дореформенной орфографии до 1940 года и позже, поэтому рядом с современной формой стройте формы с ѣ, і, ѳ и конечным ъ («Сергѣй», «Ѳеодора», «Іоаннъ»). Для коротких фамилий добавьте ошибки OCR l → t, i, 1 и разрядку («O z o l s»). Ноль по современной форме засчитывайте, только если контрольный запрос выполнен в той же орфографии, по той же газете и тому же периоду.

- **Латгальский язык.** Газеты Латгалии примерно 1945–1959 годов печатались по-латгальски, со своими формами слов и имён: veirs/sīva (муж/жена), dzym. (родился), dzeiv. (проживает), īrūsynoj- (возбудил дело), lauleibas škēršona (развод); Jānis → Joņs, Jōņs, в родительном падеже Joņa; отчество пишется как «<имя отца в род. п.> d./m.». Шаблон, построенный на латышских формах, такие записи пропускает: в одном деле «Joņa d.» не совпало с «Jāņa». Слово dāls (сын) совпадает с началом некоторых фамилий, поэтому такие фамилии ищите с заглавной буквы и читайте каждую находку. Шаблон проверяйте на объявлениях о посторонних с тем же именем из той же газеты.

- **Одна женская форма — несколько мужских семей.** Женская форма может происходить от разных мужских: латышская на -e — и от мужской на -e (общего рода), и от мужской на -s; на -a — от -s, -is или -a; литовские -ienė, -aitė, -ytė — от -as, -is, -us. В одном деле фамилия семьи была мужской на -e, а женщин с той же формой собрали из официального вестника как вероятных сестёр и невесток; объявление о разводе, где муж носил форму на -s, показало, что такая женщина может принадлежать другой, отдельной семье. Похожая ошибка там же: объявление 1940 года к «госпоже» с этой фамилией сочли обращённым к жене брата, не проверив семью с мужской формой на -s в том же городе. Поэтому для каждой однофамилицы выводите все мужские формы, которые дают её фамилию, ищите их тоже и записывайте неоднозначность рядом с ней в списке кандидатов. Членом искомой линии её считайте только тогда, когда документ связывает её с мужчиной в мужской форме семьи (муж, отец, общий адрес, общий нотариус). Совпадение женской формы — более слабый признак, чем совпадение мужской.

- **Конечное -e в дореволюционной русской печати.** Имперская печать часто передавала латышское конечное -e через «-э» (Kalnīte → «Калнитэ»), а современные источники пишут «-е». Запрос в форме эпохи и запрос в современной форме запускайте отдельно и проверяйте каждый на известной находке. Короткая фамилия на «-е» совпадает с обычными словами: в одном деле современная форма дала тысячи совпадений, в основном наречие, а форма на «-э» — несколько десятков, и все о нужном человеке. OCR превращает «-э» в «-а» и портит имена с «І» («Іоаннъ» → «Гоаннъ», «Тоаннъ»), поэтому ищите фамилию без имени и читайте совпадения на странице.

### Официальная перемена фамилии в 1920–1940-х годах

Если документальный след семьи с немецкой, русской, неблагозвучной или «сословно окрашенной» фамилией обрывается в 1920–1930-х годах либо у человека появляется новая национальная фамилия без следов брака и усыновления, проверьте официальные публикации о перемене фамилий:

- **Эстония (*Nimede eestistamine*, 1920–1940).** В ходе массовой эстонизации фамилий (особенно в 1935–1940 годах) около двухсот тысяч жителей сменили немецкие, русские и шведские фамилии и имена на эстонские. Заявления и решения печатались в приложении к правительственному вестнику (*Riigi Teataja Lisa*) с указанием прежней и новой фамилии, муниципалитета и нередко членов семьи. Проверяйте переходы в обе стороны: от старой фамилии к новой для потомков и от эстонской фамилии назад к дореформенной для метрик и ревизий.
- **Латвия (1920–1940).** По законам о перемене фамилий 1920 года и особенно 21 декабря 1939 года (*Likums par uzvārdu maiņu*, волна латышизации немецких и неблагозвучных фамилий в конце 1939 — первой половине 1940 года) каждое прошение с прежней и избираемой фамилией обязательно публиковалось в *Valdības Vēstnesis* (доступен на `periodika.lv`, `source-strategy.md`, раздел 5). Ищите в вестнике и прежнюю, и новую фамилию с учётом падежей и старой орфографии ранних лет.
- **СССР (1924–1940).** По постановлению ВЦИК и СНК РСФСР от 14 июля 1924 года «О праве граждан изменять свои фамилии (родовые прозвища) и имена» (и аналогичным актам других союзных республик) совершеннолетние граждане меняли фамилию и имя в уведомительно-регистрационном порядке с обязательной публикацией платного объявления в центральной газете («Известия») или местной официальной печати, где указывались прежнее и новое ФИО и место жительства или регистрации. Указ Президиума Верховного Совета СССР от 31 марта 1940 года передал разрешение на перемену фамилии и имени отделам ЗАГС НКВД и прекратил практику массовых газетных публикаций; для более поздних перемен ищите актовую запись о перемене имени, отметки в первичных актах о рождении/браке и графу «изменял ли фамилию, имя» в кадровых, партийных и следственных анкетах.

Совпадение фамилии в газетном объявлении о перемене — поисковая гипотеза: отождествляйте человека по имени и отчеству, месту жительства, возрасту и вписанным в объявление членам семьи (`evidence-protocol.md`, «Identity resolution»).

### Case, transliteration and mixed scripts

Keep original spelling for local comparisons. Build search keys separately for the tool's actual capabilities.

- **Case.** Standard SQLite's built-in `lower()` handles only ASCII, and `LIKE` is case-sensitive outside ASCII by default. For Cyrillic, use Unicode-aware comparison such as Python `str.casefold()` on both strings. Keep the original record spelling alongside the key. [SQLite `lower()`](https://sqlite.org/lang_corefunc.html#lower), [SQLite `LIKE`](https://sqlite.org/lang_expr.html#like), [Python `casefold()`](https://docs.python.org/3/library/stdtypes.html#str.casefold).
- **Transliteration and word order.** Use known spellings and search behavior to choose forms, e.g. Evgeniy/Evgeny or Dmitriy/Dmitry. Try `First Last` and `Last First` when word order affects the field. See section 4.
- **Mixed scripts.** When parsing names or pseudonyms, use a pattern supporting the relevant letters, diacritics, spaces, hyphens and apostrophes. ASCII mode restricts Unicode matching. Check lookalike Cyrillic and Latin characters against the original and retain distinct variants. [Python Unicode matching rules](https://docs.python.org/3/library/re.html#regular-expression-syntax).

### Given-name dictionaries

For Russian given names consider N. A. Petrovsky's «Словарь русских личных имён» ([publisher's description and indexes](https://slovari.ru/default.aspx?p=312&s=0)). Check the individual entry and labels for each form. Cite the edition or link. Use it to find search variants and verify against records. Historically related names can function as independent given names. Preserve source names and patronymics, and avoid merging people on dictionary relationships alone. Use dictionaries appropriate to other languages and traditions.

## 4. Practical query matrix

For a key person choose useful combinations based on known details and how the search works:

1. Full surname, given name and patronymic.
2. Surname and initials.
3. Given name without patronymic.
4. Birth or previous surname.
5. Masculine or feminine surname ending, if applicable.
6. Pre-reform and modern spelling.
7. Cyrillic and justified Latin transliterations.
8. Local-language form.
9. Year range reflecting estimated age, rounding and collection coverage.
10. Name plus spouse, parent or child.
11. Name plus old and new place names.
12. Name plus occupation, social estate, military unit, conscription or evacuation place.

Log variants actually used, including unsuccessful searches, in `search-log.csv`. The matrix need not be exhausted in each database.

Comparing significant variants' result counts with identical filters can suggest a further check. Counts depend on collection coverage, duplicates, OCR and search mode as well as surname frequency. Prioritize a form or regional cluster using the family's place, time and other evidence. Counts cannot establish an original surname, origin or kinship. If the comparison influenced the plan, log the database, filters and date in `search-log.csv`.

### Databases with exact field matching

Choose name forms under section 3, `SKILL.md` step 4 and `field-lessons.md` section 2 on name traps. For exact-match searches (ОБД «Мемориал», GWAR, books of memory):

1. **Try useful combinations.** Changing one field at a time may miss records with several variant fields when all filled fields must match. Select combinations by language, period and known documents, extending them where useful. For example, Георгиевич, Егорович and Юрьевич can be hypotheses about the father's name. They do not prove identity or interchangeable legal names. An exhaustive cross-product is unnecessary.
2. **Track commonly confused names as separate hypotheses.** Mark these in the log and verify that each hit identifies the same person.
3. **If a surname may be unrecognizable**, search given name and patronymic without surname in the relevant year or place. Filter results locally by year, place and surname similarity.

## 5. Dates and calendars

- Preserve the date as written and a separate normalized field.
- Identify the calendar as `Julian`, `Gregorian`, `unknown` or another specified calendar.
- Explain conversions and any use of a modern-calendar birthday.
- During transitions, institutions and territories could use different calendars. For Galicia and Bukovina, Austrian jurisdiction alone cannot identify a register's calendar. Check denomination, period and the specific book's practice. Treat a 12–13-day difference as a hypothesis (`habsburg-galicia-bukovina.md`, section 3).
- In Julian dates, the Gregorian offset is 11 days from 29 February 1700 through 28 February 1800, 12 days from 29 February 1800 through 28 February 1900, and 13 days from 29 February 1900 through 28 February 2100 ([USNO calendar rules](https://aa.usno.navy.mil/faq/calendars)). Under the [decree introducing the Western European calendar](https://projects.rusarchives.ru/statehood/08-34-dekret-kalendar-1918.shtml), 14 February followed 31 January 1918 in Russian civil use. If a later record, register or inscription differs from a parish entry by precisely the period's offset, check calendar conversion. The offset alone does not establish identity. Keep both dates with calendars.
- For transitional Russia, check book headings, calendar labels and independently dated events. Church and civil registers may have continued in parallel. A name matching the saints' calendar is a weak clue. Verify the record's calendar separately.
- **Weekday check for an uncertain year or month.** When a filename, catalogue label or missing heading leaves the year or month of a register section in doubt, compute the weekday of its baptism dates for each candidate. Convert Julian dates to Gregorian first. Where the parish usually baptized on Sundays, a Sunday cluster may favor one candidate. Check feast days and local practice before relying on the pattern. Use baptism dates, not birth dates, and enough entries to see a pattern. Some years share the same calendar, so weekdays alone cannot choose between them. Without a cluster the check is inconclusive. Confirm against a heading, dated certification or adjoining section.
- If one day of discrepancy remains after conversion, verify the period's offset and whether both records concern the same event. Keep birth, baptism and later celebration dates separate.
- Compare a later birth date against baptism and registration dates in the parish book. If the source calendars are established, compare converted dates and nearby birth entries, including preceding days. This may yield a candidate. Keep all original dates and field names, then test identity by family, place and other distinguishing details.
- A family date may be a name day. If consistent with the name, parish calendar and family practice, check the saint's feast and nearby birth entries, including the preceding days. Distinguish the celebration's year and calendar from the register's calendar. Verify this explanation against parents, baptismal sponsors and other records.
- Census, military card or death ages may be rounded. Record a derived birth date as a range.

## 6. Record types by period

### Russian Empire and neighboring jurisdictions

- Parish registers and civil acts.
- Premarital inquiries and marriage-act attachments. Use series names in `field-lessons.md`, section 1 on marriage investigations and premarital inquiries.
- Confession lists.
- Revision lists (ревизские сказки), supplements and corrections.
- Emancipation charters (уставные грамоты), redemption files and related land records.
- Family and household lists.
- Censuses.
- Recruitment and military records.
- Austro-Hungarian conscription lists and service records (Musterungslisten, Grundbuchblätter) for people born in Galicia or Bukovina.
- Land cadastres (Josephine 1785–1789, Franciscan 1819–1820, and later cadastral series separately).
- Nobility, merchant, townspeople and other estate files.
- Address calendars, provincial reference books (памятные книжки) and staff lists.
- Education, court, notarial and inheritance files.
- Resettlement and emigration records.
- Periodicals, obituaries and notices.

Некоторые школьные и церковные термины легко понять неверно при пересказе, особенно на другом языке. «Законоучитель (православного исповедания)» — учитель Закона Божьего, обычная должность приходского священника, а не преподаватель права. Наблюдатель церковных школ, школа грамоты, министерское (народное) училище, церковно-приходская школа, благочинный, причт, псаломщик, епархиальное женское училище и воспитанница тоже часто искажаются в переводе. В одном деле точная цитата «законоуч. прав. исп.» попала в сводку как «преподавал право в министерской школе», и следующий раунд строил версию на этой сводке. Поэтому в сводках и переводах держите исходный термин рядом с любым пересказом.

### USSR

- ЗАГС civil acts and duplicate certificates.
- House registers and rural household books.
- Passport issuance and population registration.
- Personnel questionnaires and files.
- Military registration, awards, casualties, captivity and demobilization.
- Maternal awards from 1944 and related questionnaires as leads to children. See `field-lessons.md`, section 9, for conditions and limits.
- Evacuation, special settlement, deportation and filtration.
- Repression and rehabilitation files.
- Communist Party and Komsomol records.
- Censuses and voter lists.
- Membership lists and registration files of religious communities.
- Cemetery registers and books of memory.
- Address directories and local newspapers, including notices opening divorce proceedings. Article 24 of the [8 July 1944 decree](https://sun.tsu.ru/mminfo/2020/000462771/1944/1944_037.pdf) provided for local newspaper publication. Paragraph 3 of the [10 December 1965 decree No. 4238-VI](https://meganorm.ru/mega_doc/dop1/75/ukaz_prezidiuma_vs_sssr_ot_08_07_1944_red_ot_07_05_1986_ob/0/ukaz_prezidiuma_vs_sssr_ot_10_12_1965_N_4238-VI_o_nekotorom.html) removed this requirement. Check individual issues for notices. See `source-strategy.md`, civil registration after 1918.

Объявления о разводе особенно нужны, когда один супруг эмигрировал или пропал в 1941–1945 годах, а другой остался. В одном деле эмигрант значился на американском манифесте 1951 года разведённым, а жену искали только по довоенным местным записям и на Западе. Брак, вероятнее всего, расторг оставшийся супруг по месту своего жительства, и объявление 1944–1965 годов назвало бы обоих. Проверяйте местную и республиканскую газету города оставшегося супруга на обоих языках. Сначала выясните, входит ли блок объявлений в полнотекстовый индекс портала: если нет, ноль по фамилии ничего не значит, и полосы объявлений вероятных выпусков читают целиком (для Латвии — формулы и годы индексации в `field-lessons.md`, раздел 9, «Латвийские вестники и газеты 1920–1960-х годов как списки людей»). Для розыска родственников за рубежом в советское время рассмотрите газеты для соотечественников (например, латышскую «Dzimtenes Balss», 1958–1990, или «Голос Родины»).

### Post-Soviet period

Access to civil acts and archive files depends on country and elapsed time. Check current official requirements during research and record any proof of kinship that may be needed.

## 7. Denomination and community

Before civil registration, the relevant registrar might be Orthodox, Catholic, Lutheran, Reformed, Jewish, Muslim, Armenian Apostolic or another parish/community. Use denomination as a sourced archival clue. An old entry does not establish a person's present religious or ethnic identity.

Check inventory coverage and custody by denomination:

- **Old Believers and Edinovertsy.** Under the Russian Empire's 1874 rules, police kept Old Believers' marriage, birth and death registers ([collection of laws, §§ 21–25](https://azbyka.ru/otechnik/sekty/sbornik-zakonov/)). Look in police and provincial government fonds, e.g. [Tula Governorate district police inventories](https://guides.rusarchives.ru/funds/128/uezdnye-policeyskie-upravleniya). Also check [parish register collections](https://guides.rusarchives.ru/node/77489) for Edinoverie parishes.
- **Muslims of the Orenburg Mohammedan Spiritual Assembly.** The [National Archive of the Republic of Bashkortostan guide](https://guides.rusarchives.ru/funds/94/orenburgskoe-magometanskoe-duhovnoe-sobranie-1788-1917-gg) describes assembly documents, fond И-295. Search relevant inventories by mosque, settlement and period. Identify language and script before reading.
- **Kingdom of Poland civil acts** from 1826. Witnesses to the act (`świadkowie`) and baptismal sponsors (`rodzice chrzestni`) have distinct roles, although the same person could serve in both ([State Archive in Kalisz](https://www.kalisz.ap.gov.pl/wystawy-on-line/nadaje-ci-imie)). Designate witnesses as sponsors only where the text says so.
- **Western governorates.** Changes in ecclesiastical jurisdiction guide inventory choice. The [Orthodox Encyclopedia](https://www.pravenc.ru/text/2581048.html) describes the 1839 Council of Polotsk and uneven implementation, with a specific qualification for the Chełm diocese in the Kingdom of Poland. The [17 April 1905 Old Style provisions](https://docs.historyrussia.org/ru/nodes/529556-vysochayshe-utverzhdennye-17-aprelya-1905-g-polozheniya-komiteta-ministrov-ob-ukreplenii-nachal-veroterpimosti-2) guide searches for later changes of affiliation. Compare different authorities' books for a specific village using dates, inventories and parish maps. The 1839 and 1905 events are leads. Verify an individual's denomination separately. For reception into a church see `field-lessons.md`, section 2.

## 8. Migration scenarios

Trace the sequence of places for:

- moves within the empire;
- Stolypin-era and earlier resettlement;
- First World War refugees;
- revolution and civil war;
- collectivization, dekulakization and special settlement;
- deportation of peoples;
- evacuations in 1941–1945;
- military captivity and forced labor;
- postwar repatriation;
- labor migration and assigned employment;
- late Soviet and post-Soviet emigration.

Check departure and arrival points, adding transit stops when a document or a specific hypothesis supports them.

For a material move, keep each dated place and its role: origin, departure, transit, arrival, residence or registered affiliation. Distinguish event location, period jurisdiction/parish and current custodian. A later act in church B naming residence L and parish A does not assign either parish to an earlier birth there or identify a different family. Use period evidence and keep uncertain people/places separate.

Select plausible departure, arrival, family, land or registration records by the question and actual holdings. Follow a useful reference to its description and accessible contents. A petition or surname-only index cannot establish completed travel or identity; a decision number is not automatically an archival file number. Compare distinguishing details and provenance across stops under `evidence-protocol.md`. Keep actual checks, access limits and the next discriminating source in the existing plan; a separate map or exhaustive stop-by-stop search is unnecessary.

## 9. Archival citation

Where possible, record:

`Archive, fond, inventory, file, folio/verso or frame, file title, inclusive dates, act number, catalog URL, access date.`

These details make a screenshot or retelling independently traceable.
