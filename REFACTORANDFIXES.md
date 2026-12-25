# Журнал рефакторинга и исправлений

---

## 28.08.2026

Основной рефакторинг FSD, слоёв backend, Ant Design theme, старт мониторинга.

### Backend

#### 29. API: один модуль на ресурс (ед. число в имени файла)

Переименование файлов роутеров без смены URL-тегов:

- `branches` → `branch`, `departments` → `department`, `laboratories` → `laboratory`
- `employees` → `employee`, `samples` → `sample`, `protocols` → `protocol`
- `protocol_templates` → `protocol_template` (отделён от protocols)
- `research_methods` / `research_method_groups` → `research_method` / `research_method_group`
- `sampling_locations` → `sampling_location`, `selection_conditions` → `selection_condition`
- `well_modes` → `well_mode`, `mass_fraction_oil` → `mass_fraction`

Регистрация в `api/__init__.py` через `include_router`; индекс — `services.meta.build_api_index` + `schemas.meta`; health — тонкий handler в api (`HealthResponse`, без service: нет бизнеса).

#### 30. Models: сущности в отдельных модулях

Из монолита `laboratory.py` вынесены:

- `models/branch.py`, `department.py`, `sampling_location.py`, `well_mode.py`
- `models/selection_conditions.py` (отдельно от laboratory)

Остальные модели приведены к тому же стилю индексов/связей; публичный импорт — `models/__init__.py`.

#### 31. Services / utils: пакеты по подсистемам

**Services:**

- `services/calculation/` — `service`, `compute`, `convergence`, `intermediate`, `chloride_salts`, `fractional_composition`, `mass_fraction_oil` (вместо разрозненных `calculator.py`, `chloride_salts.py`, `fractional.py`, …)
- `services/protocol/` — `service`, `generator`, `sample_map`, `template`, `template_excel`
- `services/sample/` — `service`, `export`, `excel`
- `services/ilninm_reports/` — сборка данных + `*_excel.py` (вместо `*_generator.py`); layout Excel — в utils
- отдельные CRUD-сервисы: `branch`, `department`, `employee`, `sampling_location`, `selection_condition`, `well_mode`, `user`, `meta`
- `research_methods_tree` вместо `saved_methods_tree`

**Utils (pure / SQL-хелперы):**

- `utils/calculation/`, `utils/protocol/`, `utils/sample/`, `utils/ilninm_reports/`
- плюс `equipment_display_rules`, `excel_typing` и пр.

Направление слоёв без изменений: api → services → repositories → models; flush в service/repo, commit только в `get_db`.

#### 32. Schemas / repositories под разрезанные сущности

Новые контракты: `schemas/branch`, `department`, `employee`, `sampling_location`, `selection_conditions`, `well_mode`, `fixtures`, `meta`.  
Новые repositories: `branch`, `department`, `sampling_location`, `well_mode` (+ правка `import-linter` independence).

Контракт ответов (цель): CRUD — ORM + `response_model`; составные — Pydantic из service (`build_*_response`); `*_name` / счётчики — `@computed_field` в schemas при eager load. Добивка простого CRUD до ORM — §36.

#### 33. Core

- `core/exception_handlers.py` — единая карта доменных ошибок → HTTP + безопасная сериализация для orjson.
- Правки `deps`, `database`, `exceptions`, `responses`, `security`, `middleware`, `swagger`, `hr_client`, `http_clients`, `logger`, `config`.

#### 34. Alembic: история схлопнута в initial

- Удалены все прежние revision-файлы.
- Одна миграция `alembic/versions/04bce01fbe1c_initial.py` (`down_revision = None`).
- Схема из `POSTGRES_DB_SCHEMA` через `SCHEMA = get_database_schema()`.
- Post-write hook `alembic_rewrite_schema.py` подставляет `SCHEMA` вместо хардкода имени схемы в autogenerate.
- Обновлены `alembic/env.py`, `script.py.mako`, `alembic.ini`.

#### 35. Tooling backend / документация

- `pyproject.toml`: ruff `ARG` + ignore-variadic-names; basedpyright — unused* как error, `reportImportCycles = none` для models; import-linter — новые repositories.
- `check.py` — единый прогон format/lint/types/слоёв (`python check.py` / `--fix`).
- `.gitignore` — `REFACTOR.md`.

#### §99. Мониторинг — health, период, аудит закрытия, путь онлайн (28.08.2026)

**Сделано:** реальная проверка PostgreSQL (`SELECT 1`, latency, ok/degraded/down) в `/api/health/` и сводке; период 24h/7d/30d для сводки и журнала; версия приложения в ошибках (клиент/сервер); reporter, user_agent в БД и модалке; heartbeat с `current_path`; закрытие с optional comment и `resolved_by_name`; сортировка по умолчанию — повторы; колонка «Версия»; очистка закрытых >90 дней; `services/health.py` (api не импортирует utils). Миграция `b2c3d4e5f6a7`.

### Frontend

#### 1. Сценарии → `features`

Модалки вынесены из `widgets/*/ui/...` и из вложенного `features/Modals/*` в плоские слайсы `features/<Name>Modal` (одно действие = feature, widget только compose):

- `CreateResearchMethodModal` (из `AdminWorkspace`)
- `DeleteResearchMethodModal` (из `AdminWorkspace` — скрытие метода / удаление группы)
- `FillCalculationsModal` (из `SamplesPanel`)
- `MassFractionOilRefractionDirectoryModal` (из `RefractionTablesPanel`)
- `SelectionConditionsModal` (из `LaboratoryManagement`)
- остальные Create/Edit/Delete* (Branch, Department, Laboratory, Sample, Protocol, Role, Equipment, NdNorm, TestObject, SamplingLocation, WellMode и т.д.)
- смежные сценарии: `SaveCalculationModal`, `GenerateReportModal`, `EquipmentDefaultModal`, `MethodologyVersionChoiceModal`, `EditProtocolTemplateModal`, `EditReportTemplateModal`

Импорты в виджетах — `@/features/...`. Старый каталог `features/Modals/` удалён.

#### 2. Оркестрация → `model`

Запросы, мутации, state и handlers вынесены из `ui` в `features/<name>/model/useXxxModal.ts`.

- У перенесённых модалок: `FillCalculationsModal`, `SelectionConditionsModal`, `MassFractionOilRefractionDirectoryModal` (+ у `CreateResearchMethodModal` model уже был).
- Добавлен `model` для всех Create/Edit без него (21 слайс): Branch, Department, Laboratory, NdNorm, Protocol, Role, Sample, SamplingLocation, TestObject, WellMode + EditEquipment и остальные Edit*.
- Delete* оставлены тонкими обёртками (одна мутация в `ui` — допустимо).

Виджеты list/CRUD: оркестрация в `widgets/<Panel>/model` (`useXxxPanel`, `useXxxPanelQueries`, `useXxxPanelModals`, `useXxxPanelQuerySync`, `useXxxPanelTableActions`); `ui` — сборка.

#### 3. Ant Design: theme ConfigProvider вместо `.ant-*` снаружи

- Расширен `ConfigProvider` theme в `app/App.tsx` (цвета статуса, disabled, Select.optionPadding, Message content).
- Убраны голые/глубокие `.ant-*` и кросс-слайсовые `.modal-wrapper:has(...)` из CSS entities/features/widgets.
- Стили кнопок/чеков — через собственные className; layout без копирования look библиотеки.
- В `App.css` оставлены только оверрайды, которых нет в theme (scrollbar virtual-list, позиция message, бренд clear-icon) с комментариями «почему CSS, а не theme».
- Осознанные исключения с комментарием: `UserPicker` (`.ant-input-suffix`), `ProtocolFormFields` (disabled option).

#### 4. Query keys: `reportKeys.available`

- В `entities/Report/api/reportKeys.ts` добавлен метод `available(laboratoryId, departmentId)` по тому же паттерну, что `protocolKeys.templates.available` (под `all`, не под `lists`).
- `useAvailableReportTemplates` переведён на фабрику вместо ручной сборки `[...reportKeys.lists(), 'available', ...]`.

#### 5. Удаление метода/группы → `features/DeleteResearchMethodModal`

- Сценарий скрытия метода / удаления группы вынесен из `AdminWorkspace` в тонкий Delete* feature (мутации в `ui`, как у остальных Delete*).
- Widget только держит `deleteTarget` / open и compose модалки; тексты подтверждения и вызов `useDeleteResearchMethod` / `useDeleteResearchMethodGroup` — в feature.

#### 6. React: убрать лишний `useCallback` / `useMemo` (добивка §2)

- `widgets/*/model/use*PanelModals.ts` — обычные функции вместо `useCallback` на `setState`.
- Все `features/Delete*Modal` — `handleConfirm` без `useCallback`.
- `features/EditReportTemplateModal/model` — хендлеры без `useCallback`.
- Таблицы Sample/Protocol/Equipment/NdNorm/TestObject/Role — константа `PAGE_SIZE_OPTIONS` вместо `useMemo`.
- Тривиальные `useMemo` убраны: `useLaboratoriesWithDepartments`, `useScopeAccess` (`EMPTY_SCOPES`), Create/Edit Protocol (`items`/`full_name`), SaveCalculation (`samples`).

#### 7. Ant Design: добивка §3 в `shared/ui`

- `FormItems.css` — убран дубль темы (`#1677ff` / шрифт / hover-focus); оставлены только layout multiple-tag и скрытие arrow при clear (с комментарием «почему CSS, а не theme»).
- `TableFilter` — `TableFilterTheme` (`ConfigProvider` с нейтральной theme); CSS без копирования look; строки фильтров обёрнуты в `TableFilterTheme`.
- `Modal.css` — убрана цепочка до `.ant-btn`; margin через `.button-wrapper > *`.

#### 8. Стили / a11y / анимации

- CSS-переменные позиции/цвета: Bubble, LoadingCard, UserPicker, RegistrationNumberPicker — через `ref.setProperty`, без `style={{}}` в JSX; ExcelEditor — классы ячеек; SideBar logo — `:hover` вместо `style.opacity`.
- Убраны/сужены transition на `height` / `left` / width в CreateResearchMethodModal, MainPage, SideBar.
- `FormulaKeyboard`: `23px` → `24px`.
- Кликабельные `div`/`img` → `button` или `role="button"` + клавиатура (SideBar, MethodListItem, SamplingLocations, CalculationsMethodsPanel, шаблоны, SaveCalculation, заголовки таблиц).
- ExcelEditor textarea: `:focus-visible` outline.

#### 9. Pages → тонкие оболочки + widgets

List/CRUD-экраны похудели до маршрута, guard прав и `return <XxxPanel />` (пример: `SamplesPage` ~20 строк вместо сотен). Логика экрана — в `widgets/*Panel` / `*Workspace`:

- `SamplesPanel`, `ProtocolsPanel`, `EquipmentPanel`, `NdNormsPanel`, `RolesPanel`, `RolePermissionsPanel`, `TestObjectsPanel`, `SamplingLocationsPanel`, `RefractionTablesPanel`
- `AdminWorkspace`, `CalculationsWorkspace`, `LaboratoryManagement`
- `SideBar` (навигация + сведения о пользователе)

Удалены монолитные page CSS/TSX и виджеты-дубли: `widgets/Tables/*`, отдельный `NavigationBar`/`UserInfo`/`MethodsPanel`/`CalculationPanel` как корневые widgets.

#### 10. UI по владельцу домена (entities / shared)

| Было | Стало |
|------|--------|
| `widgets/Tables/*` | `entities/<Entity>/ui/*Table` |
| `widgets/CalculationPanel` | `entities/Calculation/ui/CalculationPanel` |
| `entities/ExcelEditor` | `entities/Protocol/ui/ExcelEditor` |
| `entities/FormulaKeyboard` | `entities/Calculation/ui/FormulaKeyboard` |
| `entities/UserPicker` | `entities/Employee/ui/UserPicker` |
| `entities/MethodListItem` (+ Sortable) | `entities/ResearchMethod/ui/MethodListItem` |
| `entities/ConfirmationModal` | `shared/ui/ConfirmationModal` |
| `entities/Tables/CalculationsTable` и др. | `entities/Calculation` / `MassFractionOilRefraction` / `SelectionCondition` |
| `shared/ui/Cards` Laboratory/Department | `entities/Laboratory` / `entities/Department` |
| `features/Cards` (Error/Loading) | `shared/ui` |
| `features/FormItems` | `shared/ui/FormItems` (+ `FormItem`) |
| `widgets/NavigationBar`, `SplitPanel`, `ThreePanel` | `shared/ui/*` |
| `widgets/UserInfo` | свёрнут в `SideBar` |

Entities без «осиротевших» UI-слайсов: только доменные слайсы (`Branch`, `Sample`, `Protocol`, …) с `api` / `model` / `ui`.

#### 11. App / shared инфраструктура

- `app/auth` — guards, wiring, `/me`; `app/layouts` — `AppLayout`; `lazyPages` + `preloadPages` (code-split страниц).
- Удалены `app/Content`, `app/data.tsx`.
- `shared/model`: `useUrlSync`, `usePageState`, обёртки `useQuery` / `useMutation` с invalidate и тостами.
- `shared/lib`: keycloak, http, notify, routing, table, validation, xlsx, formatting, errors, zustand.
- Иконки: убраны `@mui/*` и `@emotion/*`; обёртки в `shared/ui/icons` (+ React Icons / Lottie).
- Tooling: Steiger (`steiger.config.ts`, границы FSD), Prettier в `npm run fix`, `lint` = eslint + steiger + tsc; версия frontend `1.0.4`; опционально `build:analyze`.

#### 12. Frontend: добивка a11y / antd / React (хвосты §3, §6, §7, §8)

- `App.tsx` — `Button.dangerColor: '#ff4d07'`; в `Button.css` оставлен только border outlined danger с комментарием «почему CSS» (не `colorError`, чтобы не затронуть Form/Alert).
- `TablePagination` — look page-size Select через локальный `ConfigProvider` theme (как `TableFilterTheme`); `.ant-select-*` из CSS убраны.
- `FormItemWrapper.css` — комментарий «почему CSS» для размера `.ant-checkbox-inner`.
- `Modal` — закрытие через `<button>` + `aria-label` + `:focus-visible`; проп `style` с собственной разметки снят (и у `ConfirmationModal`).
- `ExcelEditor` — `.toolbar-btn:focus-visible` (в дополнение к textarea из §8).
- Убраны тривиальные `useCallback` / `useMemo`: `ResetFiltersButton`, `VisibilityScopeForm` (`selectedValues`), `SelectionConditionsForm` (`formatValue`).

**Критерий «feature vs панель» (зафиксирован):** модальный сценарий с одним намерением с экрана-родителя и одним основным потребителем-виджетом остаётся в `features`, даже если внутри шаги и локальный CRUD. В `widgets` — блоки экрана маршрута; в `entities/*/ui` — только если тот же UI открывают 2+ виджета. Перенос в `widgets` — только вместе с compose на `pages` (запрет widget→widget в FSD). По этому критерию в `features` остаются: `CreateResearchMethodModal`, `SaveCalculationModal`, `FillCalculationsModal`, `SelectionConditionsModal`, `MassFractionOilRefractionDirectoryModal`, `EditProtocolTemplateModal`, `EditReportTemplateModal`.

**Явно не входило в эту добивку:** массовый перевод типографики на `rem`, массовое выравнивание отступов под шкалу.

#### 13. Frontend: хвосты §1 / §6 / §8 / public API

- Удалён мёртвый дубль `widgets/AdminWorkspace/ui/CreateResearchMethodModal/` (§1: импорт уже шёл из `@/features/CreateResearchMethodModal`).
- Добиты тривиальные `useCallback` / `useMemo` (§6): Create/Edit model-хуки, `EditProtocolTemplateModal`, `FillCalculationsModal`, `SaveCalculationModal`, `EquipmentDefaultModal`, `SelectionConditionsModal`, `MassFractionOilRefractionDirectoryModal`; в widgets — `totalPages`, `navigateHome` / `closeModal` / клики навигации, `SideBar` (кроме нетривиального `navigateTo`), `CalculationsWorkspace`, `AdminWorkspace`, `SamplingLocationsPanel*`.
- Хвосты §8 без `style={{}}` на своей разметке: снят проп `style` у `UserPicker` / `RegistrationNumberPicker`; `SortableMethodListItem` — CSS-переменные через `ref.setProperty`.
- a11y: `Layout` — настройки через `<button>` + `aria-label` + `:focus-visible`; `ExcelEditor` ячейка — `role="gridcell"` + `tabIndex` + Enter/Space + `:focus-visible`.
- Public API shared: `icons.css` подключён из `shared/ui/icons/index.ts` (убраны глубокие импорты); `logoImage` и `fonts.css` — через `shared/assets/index.ts`.

#### 14. Frontend: data-layer хвосты (entity-hooks, FSD imports)

Добивка после §1–2 / §10: feature/widget больше не зовут `*Api` напрямую — только entity-hooks; внутри слайса Calculation — относительные импорты.

- `entities/ResearchMethod`: `useSavedMethodsTree`, `useFixtureDirectories` (+ расширен `useFixtureQueries`); `useResearchMethodsForGroupCreate`, `useResearchMethodQueries` (`fetchResearchMethod`, `laboratoryHasResearchMethods` с notify при ошибке).
- `entities/Sample`: `useSampleQueries` (`fetchSamplesByRegistrationNumber`).
- `entities/Calculation`: `useCalculationQueries` (`fetchCalculationsBySampleIds`); в `useCalculationPanel` / `CalculationPanel` убран самоимпорт `@/entities/Calculation`.
- `CreateResearchMethodModal`: `useFixturePrefill` и список методов для группы — через entity-hooks (не `fixturesApi` / `researchApi`).
- `AdminWorkspace` / `LaboratoryManagement`: вместо локальных `useAdminRegistrationData` / `useLaboratoryHasMethods` — `useSampleQueries` + `useCalculationQueries` / `useResearchMethodQueries`; тонкие widget-обёртки удалены.
- `useUrlSync`: комментарий «почему» у `eslint-disable` exhaustive-deps при монтировании.

#### 15. Frontend: права без Outlet + мёртвый код / CSS-хвосты

Добивка после аудита; без смены решений §3 / §10 / §12 (толстые модалки в `features`, `@x` по владельцу UI, осознанные `.ant-*`).

- Права: `useOutletContext` убран из `entities/Role`. Добавлены `PermissionsContext` + hooks; value задаёт `app/layouts/AppLayout` после `/me`. `useCan` / `useScopeAccess` / `usePermissionsContext` читают React Context. `MainPage` / `HelpPage` переведены на тот же контекст. (Обёртка Provider позже вынесена в `app` — §37.)
- Удалён мёртвый `Can`.
- `MassFractionOilColorField` импортирует `ParallelCard.css` (классы больше не зависят от побочного монтирования `ParallelCard`).
- Мёртвый public API: `shared/ui/Tour`, alias `FormWrapper` и неиспользуемый `FormItemWrapper` (+ CSS), реэкспорт `CloseCircleFilled`.
- Пустые className без селекторов: `loading-text`, `range-calculation-section`, `ranges-container`, `research-method-select`.

#### 16. Frontend: добивка аудита (права UI / public API / CSS карточек)

Хвосты после §15 и сверки с решениями §3 / §7 / §10 / §12; без отката осознанных исключений (antd CSS, FormulaKeyboard в Calculation, Modal `.button-wrapper > *`, mobile-first вне скоупа).

- `minimize` убран из `PermissionsContextValue`. Свёртка сайдбара: `AppLayout` → `Outlet context={{ sidebarCollapsed }}`; `MainPage` читает через `useOutletContext` (только layout UI, не права).
- Мёртвый код Role: удалён `visibilityScope.ts` (`isScopeUnrestricted` / `isVisibleInScope` / `isLaboratoryCardAccessible`); убран `emptyPermissionsFallback`; из public API `Role` сняты неиспользуемые снаружи `checkPermission`, `canAccess*`, `mergePermissions` (остались внутри слайса для hooks).
- Public API Calculation: снаружи убраны `calculationApi` и `useRegistrationNumberSearch` (потребители — entity-hooks / относительные импорты внутри слайса).
- `LaboratoryCard` / `DepartmentCard`: убрана лишняя обёртка `div.button-wrapper` поверх `Button`; flex через scoped `.laboratory-card-actions .button-wrapper` / `.department-card-actions .button-wrapper`.

#### 17. Frontend: кросс-слайсовый CSS / префиксы классов / мёртвый public API

Добивка после повторного аудита; без отката §3 / §7 / §10 / §12.

**Кросс-слайсовый CSS → пропсы владельца:**
- `CalculationsTable` — `variant="modal"`; стили модалки в `CalculationsTable.css` (`--modal`); `FillCalculationsModal` больше не трогает `.calculations-table*`.
- `CalculationPanel` — `fillParent`; flex-высота в `CalculationPanel.css` (`--fill`); `CalculationsWorkspace` не стилизует `.calculation-panel*`.
- `NavigationBar` — `className`; `RolePermissionsPanel` / `CalculationsWorkspace` стилизуют свои классы (`role-permissions-nav`, `calculations-page-nav`).
- `Layout` — `contentClassName`; `SplitPanel` — `className` + `hideLeft` (режим редактирования расчёта в shared CSS).

**Префиксы глобальных классов** (без коллизий между слайсами): CreateResearchMethodModal, EditProtocol/ReportTemplateModal, SelectionConditionsModal, MassFractionOilRefractionDirectoryModal, LaboratoryManagement, ExcelEditor (`.table-container` → `.excel-editor-table-container`).

**Мёртвый код удалён:** `useAvailableReportTemplates`, `useEquipmentById`, `useProtocol`, `useDeleteSelectionConditions`, `useUpdateResearchMethodSortOrder` / `useUpdateResearchMethodGroup`, create/update/delete refraction table (оставлен bulk), `formatVisibilityScopeDisplay`, `getResearchMethodIntermediateFields`.

**Public API сущностей:** из `index.ts` сняты все `*Api` и лишние `*Keys` / `useCalculate`; снаружи оставлены только `branchKeys`, `samplingLocationKeys`, `wellModeKeys` (invalidate в `SamplingLocationsPanel`). Модули `api/` сохранены для внутренних импортов.

#### 18. Frontend: хвост §3 — `.anticon` → собственные className

Добивка после аудита: голые `.anticon` вне списка осознанных исключений §3 заменены на className иконки (без отката `UserPicker` / `ProtocolFormFields` / `App.css` / Modal §7).

| Было | Стало |
|------|--------|
| `DepartmentCard` / `LaboratoryCard` — `.…-settings-button .anticon` | `SettingOutlined className="…-settings-icon"` + CSS класса |
| `MethodListItem` — `.method-list-item-edit .anticon` | `EditOutlined className="method-list-item-edit-icon"` |
| `AdminWorkspace` — `.admin-page-button-settings .anticon` | `SettingOutlined className="admin-page-button-settings-icon"` |
| `ExcelEditor` toolbar — `.toolbar-btn … .anticon` | `className="toolbar-btn-icon"` на Bold/Italic/Download |

Осознанные исключения без изменений: `UserPicker` (`.ant-input-suffix` / `.anticon` у clear), `ProtocolFormFields` (disabled option), глобальные оверрайды `App.css`, селектор Modal `.button-wrapper > *`.

#### 19. Frontend: мёртвый public API / `@x` / именование `Menu`

Добивка после аудита; **без отката** §1 / §12 / §15 (толстые модалки в `features`, права через Context в `Role`, осознанные `.ant-*` / `App.css`). (Wiring Provider → `app` — §37.)

**Public API сущностей** — из `index.ts` сняты реэкспорты, которые снаружи не импортируются (модули внутри слайса / `@x` сохранены):

| Слайс | Убрано снаружи |
|-------|----------------|
| `Employee` | `useEmployeesByHsnils`, `useEmployeeSearch`, `EmployeeBrief`, `EmployeePhoto` |
| `Laboratory` | `VisibilityScopeForm`, `VISIBILITY_*_PREFIX`, `visibilityScopeToSelectValues`, `selectValuesToVisibilityScope`, `VisibilityScopeOption`, `LaboratoryWithDepartments` (оставлен `buildVisibilityScopeOptions`) |
| `SelectionCondition` | `SelectionConditionsForm` (остаётся через `@x/Sample`) |
| `Sample` | `SampleProtocol`, `formatWellDisplay`, `WELL_DISPLAY_PREFIX` |
| `Calculation` | `CalculateRequest`, `IntermediateResultValue`, `EquipmentBrief`, `CalculationFilters`, `MethodologyChoiceCandidate` |
| `ResearchMethod` | дубли `@x`/внутрянка: `useResearchMethodsByIds`, convergence/rounding/chloride helpers, `MASS_FRACTION_OIL_GROUP_NAME`, `enrichGroupMethodsWithSortOrder`, fixture entry-типы, `ResearchMethodGroupCreate`, `ResearchMethodIdentityFormValues`, `ResearchMethodsQueryState` |
| `Role` | `NAVIGATION_KEYS`, `NAVIGATION_PATH_MAP`, `ROLE_TYPE_OPTIONS`, `RoleTypeValue`, `PermissionsContextValue`, `VisibilityScopeEntity`, `SAMPLE_REQUIRED_FIELDS`, `ConfigurableNavigationKey`, `CrudPermissions`, `NavigationPermissions`, `SampleOptionalField` |

**`@x`:** `Role/@x/Laboratory` и `Role/@x/TestObject` — только `VisibilityScope` (убраны неиспользуемые потребителем типы).

**Именование:** `shared/ui/menu` → `shared/ui/Menu` (+ импорты).

#### 20. Frontend: хвост public API / NavigationBar / CalculationPanel date

Добивка после сверки аудита с решениями §1 / §3 / §12 / §16 / §17 / §19; **без отката** толстых модалок в `features`, осознанных `.ant-*` и scoped `.button-wrapper` у карточек.

**Мёртвый public API** — из `index.ts` сняты реэкспорты, которые снаружи не импортируются (модули внутри слайса сохранены):

| Слайс | Убрано снаружи |
|-------|----------------|
| `Calculation` | `CalculationPanelProps` |
| `TestObject` | `TestObjectsQueryState`, `buildSampleTypeOptionsFromCatalog`, `SampleTypeOption` |
| `Equipment` | `EquipmentMethodOption`, `EquipmentQueryState` |
| `Sample` | `SampleFormSelectOption`, `SamplesQueryState` |
| `Protocol` | `ProtocolTemplateOption`, `ProtocolsQueryState` |
| `NdNorm` | `NdNormsQueryState` |
| `Role` | `RolesQueryState` |
| `Report` | `ReportType` |
| `FillCalculationsModal` / `MassFractionOilRefractionDirectoryModal` / `SelectionConditionsModal` | реэкспорт `*Props` (тип остаётся внутренним для `createLazyFeature`) |

**Хвост §17 NavigationBar:**
- Удалены мёртвые селекторы `.departments-container` / `.laboratories-container` (классов в разметке больше нет).
- Позиционирование `.content > .navigation-bar` перенесено в `Layout.css` (владелец `layout-wrapper`).

**CalculationPanel:** DatePicker без чужого класса `date-picker` / `date-picker-error` — только `calculation-panel-date-picker` (+ `-error`).

**Осознанно не трогали (как §18 / Modal §7):** scoped `.…-actions .button-wrapper` и `.wax-precipitation-wrapper .form-item-container` — flex/gap у обёртки shared Button/FormItem через родителя слайса; не кросс-слайс «снаружи», а compose с public className обёртки.

#### 21. Frontend: хвост public API — `*Create` / `*Update` / `*ListParams` / DTO

Добивка после §19 / §20: из `entities/*/index.ts` сняты реэкспорты DTO, которые снаружи не импортируются (модули `api/` и внутренние импорты слайса сохранены). Без отката §1 / §12 (толстые модалки в `features`).

| Слайс | Убрано снаружи |
|-------|----------------|
| `Branch` | `BranchCreate`, `BranchUpdate`, `BranchListParams` |
| `Department` | `DepartmentCreate`, `DepartmentUpdate` |
| `Laboratory` | `LaboratoryCreate`, `LaboratoryUpdate` |
| `Role` | `RoleUpdate` |
| `WellMode` | `WellModeCreate`, `WellModeUpdate`, `WellModeListParams` |
| `TestObject` | `TestObjectSelectItem`, `TestObjectUpdate` |
| `NdNorm` | `NdNormMethodDataItem` |
| `Report` | `ReportTemplate`, `ReportTemplateCreate`, `ReportTemplateUpdate` |
| `SelectionCondition` | `SelectionConditions`, `SelectionConditionsCreate`, `SelectionConditionsUpdate`, `SelectionConditionsField` (поле остаётся через `@x/Sample`) |
| `SamplingLocation` | `SamplingLocationCreate`, `SamplingLocationUpdate`, `SamplingLocationListParams` |
| `MassFractionOilRefraction` | `MassFractionOilRefractionTable`, `…Create`, `…Update`, `BulkUpdateRequest` |

Оставлены снаружи типы, которые реально импортируют features/widgets (`Branch`, `NdNormCreate`, `SampleCreate`, `RoleCreate`, `TestObjectCreate`, `ProtocolFilters` и т.п.).

#### 22. Frontend: URL-sync филиала / Tour / исключения UI entities

Добивка после сверки аудита с §10 / §12; **без отката** толстых модалок в `features` и осознанных `.ant-*` / `App.css`.

- `SamplingLocationsPanel`: `selectedBranch` синхронизируется с URL (`?branchId=`): restore из query, запись при выборе/автовыборе, сброс при смене lab/dept; логика в `useSamplingLocationsPanelSelection`.
- Удалены остатки мёртвого `shared/ui/Tour/` (пустая папка после §15).
- Зафиксированы исключения «UI сущности при одном потребителе» (как у `FormulaKeyboard`): `RegistrationNumberPicker` остаётся в `entities/Calculation`, `ExcelEditor` — в `entities/Protocol` (владелец домена по §10; не переносить в feature/widget без отдельного решения).

#### 23. Frontend: безопасность keycloak / public API api-сегмента / URL-sync workspace

Добивка после аудита frontend на соответствие rules; **без отката** §12 (толстые модалки в `features`), §3 / §22 (осознанные `.ant-*`, `App.css`, UI-исключения entities).

**Безопасность — JWT в консоль убран:**
- `shared/lib/keycloak/keycloakService.ts`: удалены `console.log` содержимого/ролей токена и метод `logTokenForAnalysis`; оставлены только `console.error` при сбое refresh (без дампа JWT).

**Public API — явные реэкспорты в `entities/*/api/index.ts`:**
- Во всех 17 слайсах `export * from './…'` заменён на явный список типов, `*Api` и `*Keys` (внутренний barrel для `model` → `../api`; slice-level `index.ts` чистился ранее в §19–21).

**URL-sync — правило для workspace (зафиксировано):**

| Уровень | Куда | Инструмент |
|---------|------|------------|
| list-panel (фильтры, page, sort) | query | `useUrlSync` + zustand store |
| workspace scope (lab / dept / sample) | path | `useParams` |
| устойчивый выбор внутри экрана | query точечно | узкий хук selection (не `useUrlSync`) |
| модалки, drag, draft | memory | `useState` |

- `AdminWorkspace`: `selectedMethodId` ↔ `?methodId=` — `widgets/AdminWorkspace/model/useAdminWorkspaceMethodSelection.ts` (restore / автовыбор / сброс при смене lab-dept / reselect после удаления метода из списка); автовыбор первого метода вынесен из `useAdminWorkspace`.
- `CalculationsWorkspace` — уже по правилу: path + `sampleId` / `editCalculationId` в query.
- `RefractionTablesPanel` — path для lab/dept; выбор метода и модалка в state (deep link на справочник не требуется).

#### 24. Frontend: a11y форм / parseSearchParamInt / ExcelEditor ConfigProvider

Добивка хвостов аудита после §8 / §12 / §23; **без отката** толстых модалок в `features`, Context/хуков прав в `entities/Role`, px-типографики. (Wiring Provider → `app` — §37.)

**Связка label ↔ поле:**
- `shared/ui/FormField` — render-prop `(fieldId, labelId)`; режимы `control` (htmlFor) и `group` (aria-labelledby для upload/составных блоков).
- `shared/ui/FormItem` — заголовок через `<label htmlFor={controlId}>`, `id` пробрасывается в child через `cloneElement`.
- Переведены на `FormField`: `*FormFields` (Branch, Department, Laboratory, SamplingLocation, WellMode, Role, TestObject); модалки GenerateReport, SaveCalculation, EditReport/ProtocolTemplate.
- `UserPicker` — проп `id` на внутренний `Input`.

**URL-парсинг:**
- `parseSearchParamInt` — в `shared/lib/routing/urlParams.ts`; `CalculationsPage` и `CalculationsWorkspace` импортируют из `@/shared/lib/routing`; удалён `widgets/CalculationsWorkspace/lib/parseSearchParamInt.ts`.

**Ant Design в entity без прямого импорта:**
- `shared/ui/AntdWavelessProvider` — локальный `ConfigProvider wave={{ disabled: true }}` для toolbar `ExcelEditor` (вместо `antd` в `entities/Protocol`).

**Осознанно оставлено:**
- `HelpPage` — `<a>` без `href` у «системы поддержки пользователей» (нет URL поддержки; не плодить пустую ссылку).

#### 25. Frontend: добивка аудита — мёртвый дубль / импорт CSS / a11y label (хвост §13 / §15 / §24)

Добивка после сверки кода с §13 / §15 / §24; без отката §12 (толстые модалки в `features`), px-типографики, `HelpPage` `<a>` без `href`.

**Мёртвый код:**
- Удалён неиспользуемый дубль `widgets/AdminWorkspace/ui/CreateResearchMethodModal/` (§13: импорт уже шёл из `@/features/CreateResearchMethodModal`).

**Сборка:**
- `MassFractionOilColorField` — импорт `./ParallelCard/ParallelCard.css` вместо неверного `../ParallelCard/ParallelCard.css` (§15; `vite build` падал).

**a11y — связка label ↔ поле (закрыт хвост §24):**
- Голые `<label>` без `htmlFor` заменены на `FormField` (+ `id` на control / `labelMode="group"` для составных блоков): `SampleFormFields`, `ProtocolFormFields`, `EquipmentFormFields`, `NdNormFormFields`, `SelectionConditionsForm`, `ResearchMethodFormFields`.
- Секции `CreateResearchMethodModal`: `InputDataFieldsSection`, `MainFormulaSection`, `RoundingSection`, `MeasurementErrorSection`, `ConvergenceConditionsSection`, `IntermediateFieldItem`, `ResearchMethodGroupForm`, `ResearchMethodFixturePrefill`.
- `FormulaInput` — проп `id`, пробрасывается в `Input`.

#### 26. Frontend: хвост React Query §14

Добивка после §14; verify: `npm run lint` OK.

**React Query (VERIFIED):**
- `entities/ResearchMethod`: `useLaboratoryHasResearchMethodsQuery(laboratoryId, enabled)` — декларативный `useAutoRefetchQuery` вместо `laboratoryHasResearchMethods` + `fetchQuery`.
- `widgets/LaboratoryManagement/model/useLaboratoryManagement.ts`: убран `useEffect` → `openLaboratoryWithoutDepartments` → `fetchQuery`; probe через hook + effect только для navigate при `total > 0`.
- Из `useResearchMethodQueries` удалён `laboratoryHasResearchMethods`; `fetchResearchMethod` сохранён.

#### 27. Frontend: хвост аудита — CreateAnimatedAntdIcon / validation / lib barrel

Добивка после сверки с §8 / §12 / §19; **без отката** толстых модалок в `features` (критерий §12; повторный аудит с требованием переноса в `widgets` — отклонять).

**Стили (хвост §8):**
- `shared/ui/icons/CreateAnimatedAntdIcon.tsx`: с `motion.span` снят проброс `style` (потребители передают только `className`, напр. `animated-icon`); `style` у antd `Icon` (`fontSize`) — допустимое исключение.

**Мёртвый код:**
- `shared/lib/validation/inputValidation.ts`: удалён неиспользуемый `preserveCursorPosition` (`validateNumericInputWithComma` — в `ParallelCard`).
- `features/CreateResearchMethodModal/lib/index.ts`: убраны re-export `mapIntermediateFieldFromApi`, `serializeIntermediateFieldForApi`, `formatSavedMethodTreeTitle`, `savedLaboratoryKey` (используются только внутри `formMapping.ts` / `fixtureTree.ts`).

Verify: `npm run lint` OK.

#### 28. Frontend: хвосты available-шаблонов / menu / useCallback

Добивка после сверки REFACTOR с кодом; **без смены** контракта Report `available` (`include_deleted=True` на backend — как задано).

**Report / Protocol templates select:**
- Восстановлен `useAvailableReportTemplates` на `reportKeys.available`; `EditReportTemplateModal` переведён с paginated `list` на `available` (полный список без пагинации). Фильтр `!deleted_at` в модалке сохранён: select показывает только активные; backend `include_deleted` не менялся.
- `EditProtocolTemplateModal`: `useProtocolTemplates` → `useAvailableProtocolTemplates`; backend `available` — `include_deleted=True` + обязательный `laboratory_id` (как Report); select фильтрует `!deleted_at` на UI.

**Мёртвый дубль / React:**
- Удалён `shared/ui/menu/` (импорты уже на `shared/ui/Menu`, §19).
- Убраны тривиальные `useCallback` в `useFixturePrefill` и `useGenerateReportModal` (§6 / §13).

#### §100. Мониторинг — UI health, чипы онлайн, heartbeat (28.08.2026)

**Сделано:** карточка «Статус работоспособности сервиса» (статус + подпись PostgreSQL · latency); чипы онлайн — скругление 6px, путь на второй строке; `usePresenceHeartbeat` — `window.location.pathname` вместо `useLocation`; `FEATURES.md` обновлён.

#### §101. Мониторинг — модалка примечания при закрытии/открытии (28.08.2026)

**Сделано:** `MonitoringErrorStatusModal` — при «Закрыть»/«Открыть» в таблице и из деталей; необязательное примечание; при открытии дописка «Открыто снова: …» в `resolve_comment`, аудит закрытия не сбрасывается. Компакт: `modalWidth="450"`, 2 строки, без отдельного заголовка поля.

---

## 31.08.2026

Добивка после сверки с кодом, self-check, UI-хвосты, мониторинг.

### Backend

#### 36. Хвосты после сверки REFACTOR с кодом

Добивка после аудита «написано как сделано, но не доделано»; без смены §12 / enriched-контрактов.

**Backend — простой CRUD → ORM + `response_model` (закрыт хвост §32):**
- Убраны `build_*_response` / `*_for_response`, которые только делали `model_validate`: branch, department, laboratory, well_mode, sampling_location, selection_condition, nd_norm, equipment, protocol_template, report template, research_method / group, mass_fraction; sample get/create/update.
- api возвращает ORM; сериализация через `response_model` + `@computed_field` при eager load.
- **Оставлены enriched** (`build_*_response`): protocol, calculation, role (scopes labels), test_object (visibility_scope labels); sample list / registration numbers (protocols batch).
- health не выносился в `services.meta` (YAGNI); формулировка §29 уточнена.

#### 39. Backend: `OptionalNonEmptyStr` + `max_length` (500 на Response)

Симптом: `POST /api/laboratories/` создавал ORM, затем 500 при сериализации `LaboratoryResponse`: `Unable to apply constraint 'max_length' to supplied value None` (поле `laboratory_location=None`).

Причина (Pydantic V2): `Annotated[OptionalNonEmptyStr, Field(max_length=N)]` навешивает `max_length` на union `str | None`, и валидатор вызывает `len(None)`.

Исправление: `max_length` только в `Field(..., max_length=N)` на поле с типом `OptionalNonEmptyStr` (ограничение не применяется к `None`). То же во всех Update/опциональных полях schemas: laboratory, branch, department, equipment, nd_norm, protocol, report, research, role, sample, sampling_location, test_object, well_mode. Комментарий-правило — в `schemas/common.py` у `OptionalNonEmptyStr`.

Verify: `LaboratoryResponse.model_validate` с `laboratory_location=None` OK. Общий паттерн — `optional_string_constraints` + `self_check` в `~/.cursor/rules/03-backend.mdc`; проектные исключения — `project_agreements` в `02-global-principles.mdc`.

#### 40. Backend: self-check до старта (по слоям)

Пакет `self_check/` — отдельный модуль на слой + общий раннер:

| Модуль | Что проверяет |
| --- | --- |
| `api.py` | нет commit / httpx / models / repositories / utils / legacy query / NotFoundError в api |
| `core.py` | нет api/services/repositories/schemas вне `deps.py`; commit только в `database.py` + наличие `get_db`; httpx только в `*client*` |
| `models.py` | Mapped-quote bug, `__allow_unmapped__`, `@property *_name/_count`, PG ENUM / `mapped_column(Enum)`, запрет fastapi/httpx/верхних слоёв |
| `repositories.py` | commit / HTTP / fastapi / верхние слои / доменные raise; независимость repos (только `repositories.base`) |
| `schemas.py` | static (Optional+max_length Annotated, Pydantic V1, импорты) + **runtime** nullable constraints (`schemas_runtime.py`) |
| `services.py` | commit / HTTPException / fastapi / httpx / api / core.deps / core.responses / legacy query; **AST:** `update_*` после `flush_entity` без re-fetch ORM |
| `utils.py` | commit / HTTP / fastapi / httpx / services / api / repositories / core / доменные raise |

- `assert_all_self_checks()` в `main.py` lifespan и шаг `python check.py`.
- Отчёт группирует ошибки по слою (`[api]`, `[core]`, …).

Не ловит: бизнес-правила, БД, внешние API, `@IsAuthenticated` (декораторы закомментированы — intentional_do_not_touch).

Verify: `python check.py` OK.

#### 55. Backend/Frontend: стили шапки шаблона не сохранялись / не показывались

- При сохранении Excel `ExcelCellStyle.model_dump()` из‑за `serialize_by_alias=True` отдавал `fontWeight`/`fontSize`, а `apply_header_section_edits` читал `font_weight`/`font_size` — жирный/курсив/кегль не писались в xlsx (и затирались при сохранении). Исправлено: `model_dump(by_alias=False)` + чтение обоих вариантов ключей.
- Фронт: `normalizeCellStyles` при загрузке; в ExcelEditor усилены CSS для bold/italic/font-size; у модалки снят принудительный `font-size: 14px` на всех `div/span`.

#### 56. Backend: PATCH — ResponseValidationError после flush (updated_at)

**Симптом:** PATCH CRUD (первый — `/departments/{id}/`) → 500, `ResponseValidationError` на `updated_at`; логгер падал на `str(exc)` из‑за ORM в `errors()` → detached `__repr__`.

**Причина:** после `flush` колонка `updated_at` (`onupdate=func.now()` в `BaseModel`) обновляется в БД, но атрибут в ORM протухает; при сериализации `*Response` через `from_attributes` в async — `ResponseValidationError` / `MissingGreenlet`.

**Исправление — перечитывание после `flush_entity` в `update_*`:**

| Сервис | Функция |
|--------|---------|
| `department` | `update_department` |
| `laboratory` | `update_laboratory` (+ восстановлен `delete_laboratory`, сломанный при прошлой правке) |
| `branch` | `update_branch` (+ восстановлен `delete_branch`) |
| `well_mode` | `update_well_mode` |
| `sampling_location` | `update_sampling_location` |
| `selection_condition` | `update_selection_conditions` |
| `nd_norm` | `update_nd_norm` (всегда re-fetch, не только при смене lab/dept) |
| `report` | `update_report_template` (ветка без замены файла) |
| `protocol/template` | `update_protocol_template` |
| `research` | `update_research_method`, `update_research_method_sort_order` |
| `protocol/service` | `update_protocol` |
| `calculation/service` | `update_calculation` |

Паттерн: `await flush_entity(db)` → `return await require_<entity>_by_id(db, entity.id)`.

Уже безопасно без этой правки: `role`, `test_object` (`refresh_entity`); `equipment`, `mass_fraction`, create-ветки с re-fetch; `update_research_method_group`. `sample` — исправлено в §70 (частичный `db.refresh` ломал `updated_at`).

**Инфраструктура ошибок:**
- `core/exception_handlers.py` — handler `ResponseValidationError`, `_safe_exc_message`, безопасный `_json_safe_value`.
- `main.py` — регистрация handler.
- `models/department.py` — устойчивый `__repr__`.

**Rules:** зафиксировано в `~/.cursor/rules/03-backend.mdc` (`services.mutations.after_update_return`, уточнение `transaction_model.refresh` / `repositories.refresh_entity`), `project_agreements` в `02-global-principles.mdc`, `consistency_checks` в `05-assistant-behavior.mdc`.

#### 57. Backend: Ruff BLE001 в exception_handlers / Department.__repr__

Хвост §56: `python check.py` падал на Ruff — `except Exception` (BLE001) в защитных fallback'ах.

- `core/exception_handlers.py`: кортеж `_SAFE_FALLBACK_ERRORS` (`AttributeError`, `RuntimeError`, `SQLAlchemyError`, `TypeError`, `ValueError`) вместо слепого `Exception` в `_safe_exc_message` и в handler `ResponseValidationError`.
- `models/department.py`: в `__repr__` — `except (AttributeError, SQLAlchemyError)` (detached ORM).

Verify: `ruff check core/exception_handlers.py models/department.py` OK.

#### 58. Backend: self_check — flush → return ORM в `update_*`

Защита от регрессии §56: AST-проверка в `self_check/services_update_flush.py`, подключена из `self_check/services.py`.

- Сканирует `async def update_*` (кроме `*_for_response`) в `services/`.
- После `await flush_entity(...)` запрещён `return <параметр_функции>` без mitigation: `refresh_entity`, `db.refresh`, `x = await require_*` / `*_by_id`, либо безопасный `return await require_*` / `create_*` / `build_*_response` / `*Response(...)`.

Verify: `self_check.services_update_flush.collect_errors()` → 0 на текущем дереве.

#### 59. Backend/Frontend: отображение стилей шапки при загрузке ExcelEditor

**Симптом:** при открытии шапки протокола не видно жирный/курсив/размер/шрифт из xlsx — все строки выглядят одинаково; тулбар не отражает формат выбранной ячейки.

**Причины:**
- `extract_header_cell_styles` читал `worksheet.cell` напрямую — для объединённых ячеек стиль терялся (`MergedCell`).
- Жирный/курсив определялись только по `font.bold` / `font.italic` (не по имени шрифта и `b`/`i`).
- Шрифт (`font.name`) не извлекался и не применялся в UI.
- На фронте проверка только `fontWeight === 'bold'` без нормализации `700` и snake_case.

**Исправление:**
- Backend: `resolve_style_cell` в `utils/excel_typing.py`; улучшенный разбор стиля в `template_excel_edit.py` (+ `font_family`); сохранение `fontFamily` при записи в xlsx.
- Schema: `ExcelCellStyle.font_family` / `fontFamily`.
- Frontend: `cellStyleFormat.ts`, расширен `normalizeCellStyles`; в `ExcelEditor` — `font-family` через CSS-переменную, нормализованные bold/italic, подпись «Шрифт: …» в тулбаре при выборе ячейки.

#### 70. Backend: PATCH `/samples/{id}/` — MissingGreenlet на `updated_at`

**Симптом:** после сохранения пробы — 500, `ResponseValidationError` на `updated_at` (`MissingGreenlet`).

**Причина:** `update_sample` после `flush` делал `db.refresh` только для relationships (`attribute_names=[...]`), из‑за чего скалярные колонки (в т.ч. `updated_at` с `onupdate`) протухали.

**Исправление:** паттерн §56 — `return await require_sample_by_id(db, sample.id)` вместо частичного `db.refresh`. Self-check: запрет `db.refresh(..., attribute_names=...)` в `services_update_flush.py` (§70).

#### 71. Backend: порядок API-роутов + self-check

**Симптом:** запрос к литеральному пути (`/samples/registration-numbers/`) → 422, если раньше объявлен `/samples/{sample_id:int}/`.

**Причина:** FastAPI сопоставляет роуты в порядке регистрации; path-параметр перехватывает литеральный сегмент.

**Исправление:** `get_registration_numbers` перенесён выше `{sample_id:int}` в `api/sample.py`; `get_excel_styles_endpoint` — выше `{template_id:int}` в `api/protocol_template.py`. Self-check: `self_check/api_route_order.py`. Rules: `backend.api.router_order`, `self_check` в `03-backend.mdc` / `02-global-principles.mdc`.

#### 72. Backend: расширение self-check (api + SQLAlchemy)

**Добавлено:**

- `api_route_duplicates.py` — дубли method+path в одном `api/*.py`
- `api_path_params.py` — `{*_id}` без `:int` (allowlist `{hsnils}`)
- `api_background_tasks.py` — BackgroundTasks + request-scoped AsyncSession в handler
- `api.py` — запрет `db.refresh()` в api
- `sync_sqlalchemy.py` — `create_engine` / `sessionmaker` / `Session` в core, models, repositories
- `api_routes_ast.py` — общий AST для роут-проверок (route_order, duplicates, path_params)

**Verify:** новые модули — 0 нарушений в текущем коде; `python check.py` (Ruff → basedpyright → import-linter → self_check).

#### 73. Backend: Ruff SIM102 в `api_routes_ast.py`

**Симптом:** `check.py` падает на Ruff — вложенные `if` в `extract_path_from_decorator`.

**Исправление:** объединены условия извлечения `path` из keyword-аргумента декоратора в один `if`.

#### 80. Backend: POST /calculations/ — MissingGreenlet при CalculationResponse

**Симптом:** 500 при создании расчёта; `sample` и `research_method` — `MissingGreenlet` в `CalculationResponse.model_validate`.

**Причина:** `create_calculation` возвращал ORM после `flush` без eager load связей; `build_calculation_response` читает `sample` и `research_method` при сериализации.

**Исправление:** после `add_calculation` — `require_calculation_by_id` (как в `update_calculation`); repository уже грузит связи через `selectinload`.

#### 81. Self-check: re-fetch после create_* + дедуп browser console в Vite

**Self-check:** `services_update_flush` расширен на `create_*` (не `*_for_response`); flush = `flush_entity`, `add_and_flush`, `*_repo.add_*`; ловит `return await repo.add_*` и `return entity` без `require_*_by_id`. Исправлены `create_branch`, `create_sample`, `create_protocol`.

#### 82. Backend: CalculationResponse — MissingGreenlet на sample.branch / sampling_location

**Симптом:** POST /calculations/ — 500; `sample.branch`, `sample.sampling_location` — MissingGreenlet.

**Причина:** `get_calculation_by_id` грузил у sample только `laboratory` и `department`; `SampleResponse` читает ещё `branch` и `sampling_location` для `*_name`.

**Исправление:** `_calculation_response_load_options()` в `repositories/calculation.py` — полный набор связей sample; используется во всех list/get расчётов для ответа API.

#### 83. Self-check + rules: nested SampleResponse eager load

**Rules:** `nested_response_load` в `03-backend` — вложенный child *Response требует полного набора selectinload связей child, как в `get_<child>_by_id`.

**Self-check:** `repositories_nested_sample_load` — при `selectinload(*.sample).selectinload(Sample.*)` если начат набор SampleResponse-связей, обязательны все четыре: `laboratory`, `department`, `branch`, `sampling_location`.

#### §94. Мониторинг — сжатие стека ошибок (31.08.2026)

`utils/monitoring_error_format.py` — `compact_stack_trace` / `compact_error_message` (до 4 фреймов приложения, лимит стека 1200).

#### §95. Мониторинг — добивка UI и удаление моков (31.08.2026)

- Удалены dev-моки: `services/monitoring_mock_seed.py`, эндпоинты `POST/DELETE /api/monitoring/dev/mock-errors/`, `delete_monitoring_errors_by_fingerprint_prefix` в repository.

#### §102. Мониторинг — короткий браузер в деталях (31.08.2026)

`utils/format_short_browser.py`; в `MonitoringErrorResponse` — `browser` (`@computed_field` из `user_agent`).

#### §103. Мониторинг — период «за всё время» и путь онлайн (31.08.2026)

Период `all` в сводке и журнале ошибок.

#### §104. Мониторинг — период с бэкенда (31.08.2026)

`MONITORING_PERIOD_OPTIONS`, `DEFAULT_MONITORING_PERIOD` в `utils/monitoring_period.py`; фильтр списка ошибок по `period` на бэкенде.

#### §105. Мониторинг — без сортировки по умолчанию (31.08.2026)

Без выбора пользователя — порядок `last_seen_at desc` на бэкенде.

#### §106. Мониторинг — сжатие стека только на бэкенде (31.08.2026)

**Сделано:** удалён `compactErrorTrace.ts`; `clientErrorReporter` отправляет сырой `message`/`stack_trace`; сжатие в `prepare_error_payload` при записи.

#### §107. Мониторинг — подписи и фильтры из API (31.08.2026)

`utils/monitoring_labels.py`; в overview — `severity_options`, `source_options`, `resolved_options`, `health_options`, `presence_options`.

#### §108. Мониторинг — фильтры колонок и модалка очистки (31.08.2026)

Фильтры по повторам, версии и последнему появлению на бэкенде.

#### §110. Research methods — пустой unit в ответе и prefill всех карточек (31.08.2026)

В `ResearchMethodResponse` поле `unit` — обычная `str`.

#### §111. Мониторинг — добивка аудита (31.08.2026)

heartbeat → 403 без доступа; `MonitoringMessageResponse` из service; `require_monitoring_error_by_id`; enum через `make_enum_validator`; удалён `/resolve/`; `MonitoringErrorListFiltersDep`.

#### §112. Мониторинг — границы слоёв для периода (31.08.2026)

**Сделано:** константы периода (`DEFAULT_MONITORING_PERIOD`, `MONITORING_PERIOD_QUERY_PATTERN`, `MonitoringPeriodValue`) — канон в `utils/monitoring_period.py`; `core/deps.py` импортирует их из `utils`, не из `schemas` (import-linter: `core` → `schemas` запрещён); для overview — `MonitoringOverviewPeriodDep` вместо `Query(...)` в `api/monitoring.py`; `api` не импортирует `utils`. Проверки: `check.py` — ruff, basedpyright, import-linter, self-check OK.

#### §113. Мониторинг — категория присутствия без fallback (31.08.2026)

**Сделано:** убран fallback `engineer` для пользователя без `laborant`/`engineer` и без `is_admin`; `resolve_presence_category` → `DomainValidationError`. В `resolve_user_permissions` не-админ с пустым `role_types` → `access_granted: false`.

#### §114. database_health — переименование utils-модуля (31.08.2026)

**Сделано:** `utils/health_check.py` → `utils/database_health.py`; импорты в `services/health.py` и `services/monitoring.py`.

### Frontend

#### 36. Хвосты после сверки REFACTOR с кодом

**Frontend:**
- Удалены мёртвые `useProtocolTemplates` / `useReportTemplates` (потребители уже на `useAvailable*` с §28); public API Protocol/Report очищен.
- `expandMenu` в `useSideBar` вызывает `onMinimizeChange(false)` — `sidebarCollapsed` в Outlet (§16) не рассинхронизируется.
- Удалена пустая папка `widgets/CalculationsWorkspace/lib/` после переноса `parseSearchParamInt` (§24).

Verify: `python check.py` OK; `npm run lint` OK.

#### 37. Frontend: PermissionsProvider → `app` (wiring)

Добивка по FSD / `app_auth`: обёртка Provider — слой `app`; Context, хуки и матрица прав остаются у владельца домена.

- `PermissionsProvider` перенесён в `app/auth/ui/PermissionsProvider` (wiring дерева после `/me`).
- `PermissionsContext`, `PermissionsContextValue`, `useCan` / `usePermissionsContext` / `useScopeAccess` и конфиг прав — в `entities/Role` (без переноса матрицы в `app`).
- Из public API `Role` снят `PermissionsProvider`; наружу добавлен `PermissionsContext` для обёртки в `app`.
- `AppLayout` импортирует Provider из `../auth`.

Verify: `npm run lint` OK.

#### 38. Frontend: только light-тема + шум Vite build

- `app/index.css`: убраны тёмный дефолт Vite (`#242424` / `#1a1a1a`), `color-scheme: light dark` и `@media (prefers-color-scheme: light)`. Зафиксированы `color-scheme: light`, светлый фон и текст; глобальные стили `button` из шаблона Vite удалены (кнопки — antd / shared).
- `vite.config.ts`: `rollupOptions.onwarn` глушит шум зависимостей — `EVAL` из `node_modules` (lottie-web / vm-browserify) и `MISSING_EXPORT` для `process.version` (`@peculiar/webcrypto` + shim `vite-plugin-node-polyfills`).

#### 41. Frontend: empty-state подразделений в LaboratoryManagement

На экране лаборатории без подразделений карточка «Добавить первое подразделение» (`AddDepartmentCard` с `width: 100%`) растягивалась на всю ширину контейнера и выглядела крупнее кнопки «Добавить метод расчёта».

В `LaboratoryManagement.css` для `.empty-departments-actions` обе кнопки выровнены: `flex: 1 1 220px`, `max-width: 280px`, `min-height: 140px`; у карточки подразделения в empty-state — `width: auto`.

Добавление лаборатории — только на списке лабораторий (`viewMode === 'laboratories'`, карточка «Добавить лабораторию»), не на экране ИЛНИМ.

#### 42. Frontend: цикл рендеров AdminWorkspace / CalculationPanel

Симптом: `Maximum update depth exceeded` на `useAdminWorkspace.ts` (`setDataLoadedCallback`).

Причина: `useCalculationPanel` в `useEffect` вызывал `onLoadRegistrationData(callback)` → parent делал `setDataLoadedCallback` → ререндер → новая identity handler → снова effect.

Исправление:
- `useAdminWorkspace`: колбэк загрузки по рег. номеру хранится в `ref`, регистрация без `setState`.
- `useCalculationPanel`: регистрация один раз на `form` (актуальный handler через `ref`).
- `researchMethodsQueryStore`: setters не пишут в store, если `pageSize` / sorting / lab / dept не изменились (меньше лишних ререндеров подписчиков).

#### 43. Frontend: растягивание list-панелей (Samples и др.)

Симптом: на «Поступления проб» таблица/empty-state визуально растянуты на всю высоту с лишней пустотой.

Причина: `.samples-page-container` (и аналоги) задавали `height: calc(100vh - 195px)` **без** `box-sizing: border-box`, а padding `80px` сверху для absolute NavigationBar добавлялся снаружи → контейнер выше области `.layout .content`. Плюс Vite-стиль `body { display: flex; place-items: center }` мешал нормальному full-page layout.

Исправление:
- `Layout.css` `.content` — `display: flex; flex-direction: column` (дети заполняют высоту через flex).
- Samples / Protocols / Equipment / Roles / TestObjects / NdNorms: вместо `calc(100vh - …)` — `flex: 1 1 0`, `min-height: 0`, `box-sizing: border-box`; табличная зона — `flex: 1 1 0` + `overflow: hidden`.
- `index.css`: убран `place-items: center` у `body`; `#root` на всю ширину/высоту.

#### 44. Frontend: antd message/Select warnings + сайдбар без скруглений

- `notify`: вместо static `message.*` — instance из `App.useApp()` через `NotifyProvider` внутри `<AntApp>` (документация antd: static message не видит theme/context). Конфиг тостов — prop `message` у `AntApp`; убран `message.config` / `destroy` из `App.tsx`.
- Select: `onDropdownVisibleChange` → `onOpenChange` в filter-row Samples/Equipment/NdNorm; в `shared/ui/FormItems/Select` — алиас на `onOpenChange`.
- SideBar: у пунктов меню (`button.menu-item` / `menu-item-active`) явно `border-radius: 0` — после a11y-перевода на `<button>` появлялось скругление UA/темы.

#### 45. Frontend: горизонтальное переполнение list-панелей

Симптом: белая карточка Layout и таблица уезжают вправо, колонка «Дата создания» обрезается без нормального скролла.

Причина: в flex-ряду `content-wrapper` (SideBar + Layout) у `.layout-wrapper` не было `min-width: 0` (дефолт `min-width: auto`). Широкая таблица (`width: max-content`) раздувала колонку контента шире окна; `overflow: hidden` обрезал правый край.

Исправление:
- `layout-wrapper`: `min-width: 0`, `overflow: hidden`; сайдбар `flex-shrink: 0`.
- Samples (и соседние list-panels): цепочка `min-width: 0` / `max-width: 100%` / `overflow: hidden`.
- `SamplesTable.css`: убран `width: max-content` (как в HEAD) — таблица `min-width: 100%` + горизонтальный скролл в wrapper.

#### 46. Frontend: скролл модалки без отступа справа

Симптом: в модалках (например «Добавление пробы») полоса прокрутки с зазором от правого края.

Причина: `overflow-y: auto` был на `.body-content`, а padding `20px` — на родителе `.body`, поэтому скролл рисовался внутри отступа.

Исправление в `Modal.css`: padding у `.body` снят; у `.body-content` — `padding: 20px 20px 10px` (скролл у края); футер `.body-buttons` без отрицательных margin, `width: 100%` + свой padding.

#### 47. Frontend: лишний горизонтальный скролл таблиц

Симптом: у Протоколов (и других таблиц) горизонтальный скролл при пустой таблице / когда колонки влезают.

Причина: в CSS таблиц при рефакторинге добавили `width: max-content` (в HEAD было только `min-width: 100%`) — таблица становилась шире контейнера на сумму `size` колонок.

Исправление: убран `width: max-content` у Protocols / Equipment / NdNorm / Roles / TestObject / SelectionCondition / MassFractionOilRefraction / Calculations (Samples уже в §45).

#### 48. Frontend: чекбокс съехал / нет галочки

Симптом: в формах (типы проб и др.) чекбокс над текстом, галочка не видна.

Причина: CSS вида `.research-method-form-fields label { display: block }` попадал на корень antd Checkbox (`label.ant-checkbox-wrapper`) и ломал inline-flex раскладку.

Исправление: селекторы label в FormFields → `label:not(.ant-checkbox-wrapper)` (ResearchMethod, Protocol, Equipment, Sample, Role, TestObject, NdNorm, SelectionConditions, CreateResearchMethodModal).

#### 49. Frontend: отступы модалки «Добавление метода исследования»

- Только для этой модалки (`:has(.create-research-method-modal)`): у `.body-content` `padding-top: 0`, `padding-bottom: 24px` (остальные модалки без изменений).
- Между полями: у `.create-research-method-form-group` — `margin-bottom: 12px` (формула / значение повторяемости и т.п.).
- Между «Наименование НД» и «Условия повторяемости»: в этой модалке у `.research-method-form-group:last-child` сохранён нижний отступ 16px (раньше `:last-child { margin-bottom: 0 }` схлопывал зазор).

#### 50. Frontend: типы проб без кнопок + отступы промежуточных переменных

- `ResearchMethodFormFields`: «Выбрать все» / «Очистить» и список чекбоксов только если `sampleTypeOptions.length > 0` (при пустом справочнике — только подсказка).
- Отступы в карточке переменной: единый шаг `gap: 12px` у `.field-group` / `.field-stack` / `.range-item`; у вложенных полей, чекбоксов и блока «Округление» сняты складывающиеся `margin` (раньше `gap` + `margin-bottom` давали разный зазор между «Формула»→«Описание» и «Описание»→«Единица»).

#### 51. Frontend: ExcelEditor шаблона — стили, двойная рамка, Select

- Жирный/курсив/кегль сбрасывались: `useEffect` в `ExcelEditor` зависел от `onDataChange`, нестабильный колбэк родителя откатывал `cellStyles` к данным запроса. Синхронизация только от `excelData` (колбэк через ref).
- Двойное выделение ячейки: убраны дублирующие `outline` у `td.selected` и у textarea; остаётся `border` на выбранной ячейке.
- В редакторе `font-synthesis: weight style` — глобальный `:root { font-synthesis: none }` не давал синтезировать жирный/курсив для HeliosCondC.
- `dropdownRender` → `popupRender` в `EditProtocolTemplateModal` и `EditReportTemplateModal` (antd Select).

#### 52. Frontend: цвета кнопок (primary / danger / залипающий focus)

- Primary solid («Добавить» и т.п.): тёмный текст на синем из‑за глобального `color` на `:root`/`body` и CSS-in-JS antd. В `Button.css` — белый текст/иконки для primary solid; в теме — `colorTextLightSolid` / `primaryColor` / `solidTextColor`. Точечные `!important` у «Сохранить» в модалках условий/МД удалены как дубли.
- Danger text («Удалить»): бренд `#ff4d07` для text/link в `Button.css`.
- «Редактировать» с голубым фоном после клика: убран `:focus { background }` у action-кнопок таблиц (оставлен только `:hover`).

#### 53. Frontend: один скролл в «Редактирование шаблона»

- Убраны вложенные скроллы: у `.excel-editor-table-container` сняты `max-height`/`overflow: auto`, у `.editor-content` и `.edit-protocol-template-modal-content` — свой `overflow-y`. Скролл только у `.body-content` модалки.

#### 54. Frontend: «Редактировать» снова синяя в модалках

- В `Modal.css` у правила для `p/span/div` внутри `.body-content` убран `color: #000` — он перебивал цвет текста и иконок у action-кнопок (в т.ч. `#1890ff` у «Редактировать»).

#### 60. Frontend: breadcrumb «ИЛНиНМ» → список подразделений

**Симптом:** из админки подразделения клик по лаборатории в цепочке (`ИЛНиНМ`) открывал общий список лабораторий, а не экран подразделений этой лаборатории.

**Причина:** гонка в `useLaboratoryManagement` — эффект синхронизации state→URL сбрасывал `?viewMode=departments&laboratoryId=…` до восстановления состояния из query.

**Исправление:** восстановление из URL в `useLayoutEffect` + блокировка sync до `isUrlStateReadyRef`; в breadcrumb `useAdminWorkspace` — `labId` вместо строки из params. Добивка: гидратация при каждом изменении query (`lastHydratedUrlKeyRef`), проверка `canAccessLaboratory` вместо `canAccessFeature` без department.

#### 61. Frontend: блок «Тип пробы» и кнопки «+ Добавить …» в форме метода

**Симптом:** в карточке метода исследования поле «Тип пробы» выглядело разорванным (лейбл → кнопки → чекбоксы); у «Выбрать все» / «Очистить» — лишний focus-outline при клике; у «+ Добавить промежуточную переменную» / «+ Добавить условие повторяемости» — двойная пунктирная рамка.

**Причины:**
- Лейбл через `FormField`, действия и чекбоксы — отдельными блоками под ним.
- `empty-fields-container` и `.add-field-btn` оба с `border: dashed`.

**Исправление:**
- `ResearchMethodFormFields`: заголовок с лейблом и действиями в одной строке; чекбоксы в панели с рамкой (строка + перенос); `:focus-visible` вместо браузерного outline на текстовых кнопках.
- Порядок полей: название → единица/метод/НД → тип пробы; секции `name` | `catalog` | `sample_type`; в `ResearchMethodSingleForm` один блок вверху формы (каталог убран из середины).
- `CreateResearchMethodModal.css`: рамка только у `.add-field-btn`, у `empty-fields-container` убрана; `:focus` / `:focus-visible` на add-кнопках; `AddFieldButton` с `PlusOutlined` вместо текстового «+».
- `shared/ui/Checkbox`: `align-items: center` на wrapper — подпись по центру относительно квадрата (HeliosCondC / antd baseline).

#### 62. Frontend: синее выделение фильтров таблиц

**Симптом:** при фокусе в поле «Поиск…» (и других фильтрах строки таблицы) рамка и тень были чёрными вместо синего primary.

**Причина:** в `TableFilterTheme` заданы `colorPrimary`, `activeBorderColor`, `hoverBorderColor` и `controlOutline` на `#282828` / чёрный rgba.

**Исправление:** цвета фокуса/hover в `shared/ui/TableFilter/TableFilterTheme.tsx` приведены к `#1677ff` (как в `App.tsx`).

#### 63. Frontend: ширина и перенос в popup Select фильтров таблиц

**Симптом:** выпадающий список фильтра обрезал длинные подписи по ширине узкого столбца.

**Исправление:** `TableFilterCell` + `useTableFilterSelectPopup` — min-width = ширина столбца, max-width = столбец + соседний справа (для последнего — + слева); `popupMatchSelectWidth={false}`; текст опций — перенос, не более 2 строк (`line-clamp: 2`). Подключено во всех `*TableFilterRow` и `RolesTable`.

#### 64. Frontend: лишний скролл в коротких Select формы метода

**Симптом:** в «Погрешность измерения» (3 пункта) выпадающий список показывал скролл, хотя все опции помещались.

**Причина:** `listHeight={100}` меньше фактической высоты пунктов при виртуальном списке antd.

**Исправление:** для коротких списков в `CreateResearchMethodModal` — `virtual={false}` без `listHeight` (погрешность, округление, повторяемость, вложенное округление промежуточных).

#### 65. Frontend: селект варианта метода в панели расчёта

**Симптом:** под заголовком группы («Вязкость кинематическая») Select «При 20 °C» растягивался на всю ширину панели.

**Причина:** `FormItems/Select` задаёт `width: 100%` inline; классы `admin-page-select` / `calculations-page-select` с `470px` не перебивали.

**Исправление:** обёртка `calculation-panel-group-selector` в `CalculationPanel`; у Select в workspace — `style={{ width: 'auto', minWidth: 220 }}`, `max-width: 470px` на обёртке.

#### 66. Frontend: скачок селекта варианта метода в AdminWorkspace

**Симптом:** при переключении метода в группе (селект «Конденсат» / «Нефть» и т.п.) значение осциллировало между id 1 и 2.

**Причина:** гонка двусторонней синхронизации `selectedMethodId` ↔ `?methodId=` в `useAdminWorkspaceMethodSelection` — эффект гидратации из URL перезапускался при каждой смене state и при refetch списка методов, откатывая выбор к старому query.

**Исправление:** разделены направления sync — URL → state только при изменении `searchParams` (ref `lastHydratedUrlMethodId`), state → URL только при ненулевом `selectedMethodId`; автовыбор вынесен в отдельный эффект.

#### 67. Frontend: 422 при загрузке справочников в модалках (page_size=1000)

**Симптом:** при открытии модалки сохранения расчёта — `422` на `/api/samples/` и `/api/equipment/` (`page_size` должен быть ≤ 100).

**Причина:** lookup-хуки запрашивали `page_size=1000`, хотя API допускает пагинацию только до 100; для полного списка в scope нужно не передавать `page`/`page_size` (бэкенд отдаёт все записи).

**Исправление:** в `useEquipmentForCalculation`, `useEquipmentForScope`, `useSamplesForCalculation`, `useSamplesForProtocol` — запрос без пагинации (`undefined` вместо `1, 1000`).

#### 68. Frontend: UserPicker — сброс курсора и deprecation DatePicker

**Симптом:** при вводе первого символа в пикере сотрудника курсор сбрасывался; в консоли — warning antd Input (динамический suffix) и deprecation `popupClassName` у DatePicker.

**Причина:** `allowClear={… && Boolean(searchText)}` переключал suffix при появлении текста; в форме пробы `DatePicker` использовал устаревший `popupClassName`.

**Исправление:** стабильный `allowClear` в `UserPicker` и `RegistrationNumberPicker`; в `SampleFormFields` — `classNames={{ popup: { root: 'custom-date-picker-popup' } }}`.

#### 69. Frontend: отступы и типографика условий отбора

**Симптом:** в карточке условия («Давление» и т.п.) большой пустой отступ снизу; текст мелкий (12px).

**Причина:** grid растягивал карточки по высоте соседней колонки (`align-items: stretch`); общий селектор label давал лишний `margin-bottom`.

**Исправление:** `align-items: start` на `.conditions-grid`, уменьшен padding карточки, label/единица/input — 14px, селекторы label разделены для заголовка блока и поля; `.unit` — `align-items: stretch` в строке с инпутом, flex-центрирование текста, border-radius как у поля.

#### 74. Frontend: CalculationsWorkspace — сломан layout SplitPanel

**Симптом:** на странице расчётов левая панель методов и форма наезжают друг на друга; в AdminWorkspace всё ок.

**Причина:** обёртка `.calculations-page-body` + CSS `.calculations-page-split` сбрасывали `margin-top` и `height` у `SplitPanel` (нужны под абсолютный `NavigationBar`); `.calculations-page-nav { position: relative }` конфликтовал с Layout.

**Исправление:** разметка как в AdminWorkspace — `NavigationBar` + `SplitPanel` прямые потомки `content`; удалены лишние обёртка и переопределения SplitPanel.

#### 75. Frontend: FillCalculationsModal — лоадер вне модалки

**Симптом:** при открытии «Расчёты» с поступления проб спиннер появляется внизу страницы, а не в модалке.

**Причина:** `createLazyFeature` рендерил `FeatureFallback` в потоке `Layout` (без оболочки Modal); `LoadingCard` внутри модалки позиционируется по `.layout-wrapper .content`, а не по телу модалки.

**Исправление:** lazy-обёртка с `Modal` + `Spin` в fallback; загрузка данных — через `CalculationsTable` с `loading` (без `LoadingCard`).

#### 76. Frontend: CalculationsWorkspace — бесконечный спиннер в списке методов + antd Select

**Симптом:** слева «Методы исследования» крутится бесконечно, хотя форма справа уже есть; в консоли `[antd: Select] popupClassName is deprecated`.

**Причина:** `CalculationsMethodsPanel` получал общий `isLoading`, куда входила загрузка деталей выбранного метода; `popupClassName` в `EquipmentDefaultModal`.

**Исправление:** отдельный `isLoadingMethodsList` (только список available + bootstrap); `EquipmentDefaultModal` — `classNames={{ popup: { root: '...' } }}`.

#### 77. Frontend: warn/error из браузера в терминал Vite (dev)

**Запрос:** deprecation и runtime warning из DevTools видны не всегда — нужен вывод в терминал `npm start`.

**Решение:** dev-плагин `vite-plugins/consoleForwardPlugin.ts` — перехват `console.warn` / `console.error`, `window.error`, `unhandledrejection` → HMR → `[browser:warn]` / `[browser:error]` в терминале. Только `vite serve`, в production не подключается. (В Vite 8+ можно заменить на `server.forwardConsole`.)

#### 78. Frontend: FillCalculationsModal — лоадер не по центру

**Симптом:** спиннер в модалке «Расчёты для пробы» прижат к верху.

**Причина:** `.fill-calculations-modal-content > div:last-child` давал `flex: 1` обёртке antd `Spin`; в `CalculationsTable` (modal) не было центрирования при `loading`.

**Исправление:** селектор только на `.calculations-table-container`; класс `calculations-table-container--loading` с `align-items` / `justify-content: center`; для fallback — `flex: 0 0 auto` у единственного ребёнка `--loading`.

#### 79. Frontend: иконка «Рассчитать» не по центру кнопки

**Симптом:** `CalculatorIcon` визуально выше текста «Рассчитать».

**Причина:** кастомная иконка в слоте `.ant-btn-icon` без выравнивания flex/`line-height: 0` (в отличие от `.anticon`).

**Исправление:** `CalculationPanel.css` — `align-items: center` на кнопке и `.ant-btn-icon`, `display: block` у svg.

#### 81. Self-check: re-fetch после create_* + дедуп browser console в Vite

**Frontend:** `consoleForwardPlugin` — в терминал Vite печатается каждый уникальный warn/error один раз за сессию dev-сервера (без повторов при HMR/рендерах).

#### 84. Frontend: места отбора проб, фильтры таблиц (чекбокс), dev-warnings

**Места отбора проб — первый филиал по умолчанию:** при непустом `branchesList` и отсутствии валидного `branchId` в URL автоматически выбирается `branchesList[0]`; валидный `branchId` из URL сохраняет приоритет. `useSamplingLocationsPanelSelection.ts` — упрощённая логика без `shouldAutoSelectRef`.

**Фильтры таблиц — чекбокс и текст в одну строку:** в `TableFilter.css` для `.table-filter-select-option` / `.select-option-row` — `display: flex`, `align-items: center`, `flex-shrink: 0` у чекбокса (до §85 — inline Select; см. ниже).

**`[antd: Spin] tip only work in nest...`:** в `NdNormFormFields` и `EquipmentFormFields` — nest-паттерн (`spinning` + дочерний placeholder с min-height).

**`There may be circular references` (antd Form):** ложное предупреждение `rc-field-form@2.7.x`; в `frontend/package.json` — `overrides`: `rc-field-form` → `@rc-component/form@1.8.6`. Дополнительно: `useUrlSync` — сравнение фильтров через `areFiltersEqual` без `JSON.stringify`; `consoleForwardPlugin` — сериализация с `WeakSet` против циклических ссылок в аргументах warn/error.

#### 85. Frontend: MultiSelectColumnFilter (Ок / Отмена) в фильтрах таблиц

**Запрос:** как в SmartCard — мультиселект фильтра колонки с черновиком и кнопками **Ок** / **Отмена** внизу dropdown.

**Решение:** порт `shared/ui/MultiSelectColumnFilter/` из SmartCard (`filterSelectLayout`, чекбоксы в опциях, `popupRender` с footer). Хелпер `tableFilterMultiSelectProps` — связка с `TableFilterCell` / `useTableFilterSelectPopup` (§63).

**Подключено:** `SamplesTableFilterRow` (тип пробы, объект испытаний), `EquipmentTableFilterRow` (тип), `NdNormsTableFilterRow` (объект испытаний). Значение — из `header.column.getFilterValue()`; применение — через существующий `applyFiltersWithNewValue`.

**Удалено:** `useDeferredMultiSelectFilter` (черновик теперь внутри `MultiSelectColumnFilter`); проп `initialColumnFilters` у filter-row снят (источник — state таблицы).

**Поведение:** черновик до **Ок**; **Отмена** откатывает; закрытие dropdown без кнопок — применяет черновик (как SmartCard); `allowClear` — сразу сброс и apply.

#### 86. Frontend: лишний горизонтальный скролл после MultiSelectColumnFilter

**Симптом:** у Пробы / Протоколы / Оборудование и др. появился горизонтальный скролл при влезающих колонках; у НД — допустим.

**Причина:** `MultiSelectColumnFilter` с `getFilterSelectLayout` задавал ширину селекта до «столбец + соседний» (как SmartCard с `overflow: visible` на filter-cell); в Laborant ячейка `overflow: hidden`, таблица раздувалась шире контейнера.

**Исправление:**
- в контексте `tableFilterMultiSelectProps` (`selectPopup` задан) — селект всегда `width: 100%`; расширение только у popup (`useTableFilterSelectPopup`, §63);
- `getFilterSelectLayout` убран из filter-row;
- `overflow-x: hidden` у `*-table-wrapper` всех list-таблиц, **кроме** `nd-norms-table-wrapper` (`overflow-x: auto`).

#### 87. Frontend: селект «N строк» в TablePagination уехал вправо

**Симптом:** выбор размера страницы прижат к правому краю / обрезан.

**Причина:** `FormItems/Select` задаёт inline `width: 100%`; CSS `.table-pagination-page-size-select { width: 100px }` не перебивает inline — селект растягивался на всю правую часть футера.

**Исправление:** `TablePagination` — `style={{ width: 100 }}` на Select; у `.table-pagination` — `min-width: 0`.

#### 88. Frontend: шрифт и цвета Select в таблице vs «Поиск»

**Симптом:** в фильтрах таблицы и в «N строк» другой шрифт/размер; выделение опции в page-size — тёмно-серое, не как у фильтров.

**Причина:** `PAGE_SIZE_SELECT_THEME` с `colorPrimary: #282828`; `MultiSelectColumnFilter` без `form-item-control`; тема фильтров без `fontFamily` / `optionSelectedBg`.

**Исправление:** общий `TABLE_CONTROL_THEME` (`tableControlTheme.ts`) для `TableFilterTheme` и page-size Select; `form-item-control` на `MultiSelectColumnFilter`.

#### 89. Frontend: цвет и высота Select в таблице vs модалки

**Симптом:** в фильтрах таблицы селект темнее/выше, чем в модалках; после §88 стал ещё выше.

**Причина:** `TABLE_CONTROL_THEME` отличался от App (`colorBorder #babfc7`, `fontSize 13`, кастомные option-цвета); у multi-select в фильтре `align-items: flex-start` и `padding-block` раздували пустой селект.

**Исправление:** `TABLE_CONTROL_THEME` — те же токены, что у модалок (`#d9d9d9`, `borderRadius 8`, `fontSize 14`, `controlHeight 32`); пустой multi-select — одна строка 32px, с тегами — прежний перенос до 58px.

#### 90. Frontend: placeholder селекта фильтра в две строки

**Симптом:** «Выберите типы» в фильтре таблицы переносится на две строки; у «Поиск…» — одна.

**Причина:** у `mode="multiple"` placeholder внутри `.ant-select-selection-overflow` с `flex-wrap: wrap` в узкой колонке.

**Исправление:** для пустого multi-select — `flex-wrap: nowrap` на overflow; у placeholder — `white-space: nowrap` + ellipsis; у single `table-filter-select` — то же для item/placeholder.

#### 91. Frontend: двойной лоадер при переходе между страницами

**Симптом:** при навигации сначала спиннер на весь outlet (без карточки Layout), затем `LoadingCard` внутри страницы.

**Причина:** `RouteFallback` с `min-height: 100vh` рендерился вне оболочки Layout; `Suspense` был на каждой lazy-странице отдельно.

**Исправление:** единый `Suspense` в `AppLayout` вокруг `Outlet`; `RouteFallback` — `Layout` + `LoadingCard` (`minDuration={0}`); предзагрузка чанка по `mouseenter` в сайдбаре (`preloadPageByPath` из `app`, колбэк `onPreloadPath` в `SideBar`).

#### 92. Frontend: `tsc -b` — consoleForwardPlugin и хвосты после §91

**Симптом:** ошибка TS в `vite-plugins/consoleForwardPlugin.ts`; `tsc -b` падал также на `SideBar`, `preloadPages`, `useSamplingLocationsPanelSelection`.

**Причина:** в Vite 7 `configureServer` может быть object-hook, `Parameters<Plugin['configureServer']>` невалиден; дублирующийся `onMouseEnter` в `SideBar`; `noUncheckedIndexedAccess` на `split('?')[0]` и `branchesList[0]`; `vite-plugins` не были в `tsconfig.node.json`.

**Исправление:** тип `ViteDevServer` в `logUnique`; `vite-plugins/**/*.ts` в `include` `tsconfig.node.json`; один `onMouseEnter` (иконка + preload); guard на `branchesList[0]`; деструктуризация pathname в `preloadPageByPath`.

#### §94. Мониторинг — сжатие стека ошибок (31.08.2026)

`entities/Monitoring/lib/compactErrorTrace.ts` — `compactClientErrorPayload` в `clientErrorReporter`.

#### §95. Мониторинг — добивка UI и удаление моков (31.08.2026)

- Таблица ошибок: ужаты колонки, ellipsis в «Описание», короткие placeholder фильтров, `overflow-x: auto`, `min-width: 760px`, кнопки `size="small"`.
- Модалка деталей — `shared/ui/Modal`; скролл страницы — внутри таблицы, не под NavigationBar.
- Смена статуса: `notify.success` / `notify.error` в `useMonitoringMutations`; обновление модалки только в `onSuccess` мутации.

#### §96. Мониторинг — двухколоночный layout (31.08.2026)

**Сделано:** `MonitoringPanel` — grid: левая панель (`monitoring-page-sidebar`) со сводкой и онлайн, правая (`monitoring-page-main`) с журналом ошибок; на `<992px` — одна колонка, таблица ниже.

#### §97. Мониторинг — панель с границей и таблица без горизонтального скролла (31.08.2026)

**Сделано:** обёртка `monitoring-page-panel` (border, единый фон); скролл левой колонки внутри панели у разделителя. `MonitoringErrorsTable` — prop `embedded`: рамка контейнера таблицы, `colgroup` с процентами, без resize колонок; фиксированные ширины колонок в embedded.

#### §98. Мониторинг — компактная модалка деталей (31.08.2026)

**Сделано:** `modalWidth="550"`, сетка метаданных 2×N, сообщение и стек в отдельных блоках; бейджи уровня/статуса как в таблице.

#### §102. Мониторинг — короткий браузер в деталях (31.08.2026)

В модалке деталей показывается `browser` из API.

#### §103. Мониторинг — период «за всё время» и путь онлайн (31.08.2026)

`PresenceHeartbeat` внутри Router — heartbeat при смене `pathname`, инвалидация overview.

#### §104. Мониторинг — период с бэкенда (31.08.2026)

В overview — `period_options`, `default_period`; фронт берёт варианты и подписи из API.

#### §105. Мониторинг — без сортировки по умолчанию (31.08.2026)

Убрана начальная сортировка по `occurrence_count` в UI.

#### §107. Мониторинг — подписи и фильтры из API (31.08.2026)

Удалён `labels.ts`; `getMonitoringOptionLabel` для отображения.

#### §108. Мониторинг — фильтры колонок и модалка очистки (31.08.2026)

Колонки таблицы + `MonitoringCleanupConfirmModal` вместо `AntModal.confirm`.

#### §109. «Показать» — prefill второй карточки фракционного состава (31.08.2026)

**Сделано:** в `buildCalculationFormPrefill` ключ полей card2 приведён к `${methodId}_${fieldName}_card_2` (как в `ParallelCard` и `prepareInputData`); раньше использовался суффикс `_2`, из‑за чего «Показать» заполняло только первую карточку.

#### §110. Research methods — пустой unit в ответе и prefill всех карточек (31.08.2026)

В `buildCalculationFormPrefill` — `getCalculationFormFieldName` и обход `input_data.fields` с `card_index` для всех методов.

#### §111. Мониторинг — добивка аудита (31.08.2026)

`monitoringQueryStore`, URL sync, модалки в `features/*`, `monitoringKeys.overviews()`, `AppErrorBoundary` через `shared/ui/ReactErrorBoundary`.

---

## 01.09.2026

Точечные правки мониторинга и SideBar.

### Backend

#### §115. Мониторинг — сортировка по версии (01.09.2026)

- `repositories/monitoring.py` — `app_version` в `sort_mapping` для сортировки журнала ошибок.

### Frontend

#### §115. Мониторинг — запятая в мс и иконки SideBar (01.09.2026)

- Задержка PostgreSQL в сводке — `formatNumberForDisplay` (12,5 мс).
- SideBar: `LineChartAntdIcon` («Градуировочный график»), `BugAntdIcon` («Мониторинг»).
- Колонка «Версия» в таблице ошибок — `enableSorting: true`.

#### §116. Поиск ФИО — инверсия раскладки (01.09.2026)

- `shared/lib/formatting/normalizeFioSearch.ts` — `normalizeFioSearch` / `matchesFioSearch` (пакет `convert-layout`, как в SmartCard).
- `employeesApi.searchByFio` / `searchByFioAndLaboratory` — нормализация на границе API (`bdfy` → `иван`).
- Покрывает все `UserPicker` (пробы, протоколы, расчёты); фильтр колонки «Добавил пробу» в таблице проб — `matchesFioSearch`.

#### §117. Фракционный состав конденсата — объёмные доли (02.09.2026)

- Причина: в § refactor `2121780` поля переименованы «Объемная» → «Объёмная» в фикстуре и расчёте; методики в БД со старыми именами полей перестали отдавать объёмные доли.
- `utils/calculation/fractional_keys.py` — `get_fractional_card_value`, алиасы legacy-ключей, нормализация «Объемная» → «Объёмная» в `normalize_fractional_key`.
- `services/calculation/fractional_composition.py` — чтение объёмных долей через хелпер.
- `services/protocol/generator.py` — `_iter_fractional_condensate_rows` через `normalize_fractional_key`.
- `entities/ResearchMethod/lib/calculation.ts` — `normalizeFractionalKey`; таблица расчётов (`tableUtils`, `calculationsTableColumns`).

#### §118. Мониторинг — DateRangePicker «Последнее» (07.09.2026)

### Backend

- Фильтр журнала: `last_seen` (ILIKE по `to_char`) заменён на `last_seen_at_from` / `last_seen_at_to` через `parse_date_range` + `add_date_range_filter` по `updated_at`.
- Период сводки (`period` → `period_since`) по-прежнему ограничивает нижнюю границу; диапазон колонки накладывается дополнительно.

### Frontend

- Колонка «Последнее»: `RangePicker` + `getDateRangePresets()` (как в пробах/оборудовании).
- URL/store: `last_seen_at_from` / `last_seen_at_to`.
- `getDateRangeFilterValue` вынесен в `shared/lib/formatting` (единый хелпер для таблиц).
- SideBar «Мониторинг»: `PulseIcon` (как `BiPulse` в SmartCard) с анимацией линии вместо `BugAntdIcon`.
- Закрытие/открытие ошибки: `useUpdateMonitoringErrorStatus` инвалидирует `monitoringKeys.errors()` и `monitoringKeys.all` — таблица и сводка обновляются без перезапуска.

#### §119. Мониторинг — from_app в heartbeat и ширина online-chip (07.09.2026)

### Backend

- `HeartbeatCreate.from_app: bool = False`; `record_heartbeat` без `from_app=true` отвечает ok и presence не пишет (как в SmartCard).

### Frontend

- `monitoringApi.sendHeartbeat` всегда дописывает `from_app: true`.
- `.monitoring-online-chip` — `width: 100%`, список `align-items: stretch`.

#### §120. Мониторинг — цвет пути в деталях и Warning через console.error (07.09.2026)

**Сделано:**

- В модалке деталей путь (`path`) — цвет `#5f6770`, как у online-chip path.
- `clientErrorReporter`: сообщения с префиксом `Warning:` из `console.error` пишутся с severity `warning` (React/antd DEV).
- `FEATURES.md` обновлён.

#### §121. Мониторинг — fingerprint без пути страницы (07.09.2026)

**Сделано:**

- `compute_error_fingerprint` больше не учитывает `path`: одинаковая ошибка на разных страницах — одна запись.
- При повторе обновляются `path` (последнее появление) и `summary`.
- `summary` без пути (путь только в деталях).
- То же в SmartCard.
- `FEATURES.md` обновлён.

#### §122. normalizeFioSearch → shared/lib/formatting (07.09.2026)

**Сделано:** `normalizeFioSearch` / `matchesFioSearch` перенесены с корня `shared/lib/` в `shared/lib/formatting/` (как остальные строковые UX-хелперы); импорты через `@/shared/lib/formatting`.

#### §123. Date-range фильтры — односторонние границы (07.09.2026)

**Сделано:**

- `getDateRangeFilterValue` допускает только «с» или только «по» (как URL/API и `add_date_range_filter`).
- `matchesDateRange` вынесен в `shared/lib/formatting`; односторонняя граница реально фильтрует (раньше при одной дате клиентский filterFn пропускал все строки).
- В filter-row RangePicker: `allowEmpty={[true, true]}` (документация Ant Design).
- Удалены дубли `tableUtils.matchesDateRange` у Sample/Protocol; Equipment `dateRangeFilterFn` делегирует в shared.

#### §124. Frontend справочники SampleType и TestPurpose (08.09.2026)

**Сделано:**

- FSD-слайсы `entities/SampleType` и `entities/TestPurpose` (api, keys, hooks, FormFields) по образцу WellMode без `branch_id`.
- Features Create/Edit/Delete модалки для обоих справочников.
- Widgets `SampleTypesPanel` / `TestPurposesPanel` — простой список имён + CRUD; pages-обёртки.
- SideBar «Справочники»: `/sample-types`, `/test-purposes`; lazy routes, preload; `ProtectedRoute` через уже существующие ключи `sample_types` / `test_purposes` в `NAVIGATION_PATH_MAP`.

#### §130. sample_types/test_purposes: колонки audit hash (09.09.2026)

**Сделано:**

- В `c3d4e5f6a7b8` create_table выровнен с `BaseModel` (`*_by_hash`, `String(255)`, `DateTime(timezone=True)`).
- Догоняющая `d4e5f6a7b8c9` добавляет недостающие hash-колонки на уже применённой БД (идемпотентно).

#### §133. Сайдбар — разные иконки справочников (09.09.2026)

**Сделано:**

- Типы проб → `TagsAntdIcon`, цели испытаний → `FlagAntdIcon`, нормы НД → `FileProtectAntdIcon`.

#### §132. README — поля Sample/Protocol после переноса (09.09.2026)

**Сделано:**

- Sample: убраны заявки/план/акт отбора; оставлены место деятельности заказчика и НД на объект.
- Protocol: добавлены дата акта, заявка, НД метода отбора, план отбора.

#### §131. Поля заявки/плана/акта отбора — с Sample на Protocol (09.09.2026)

**Сделано:**

- Миграция `e5f6a7b8c9d0`: колонки на `protocols`, drop с `samples`; в `roles.scopes` ключи `visible_fields` перенесены samples → protocols.
- Backend/Frontend: `PROTOCOL_OPTIONAL_FIELDS`, форма протокола + canShow; порядок полей пробы по ТЗ.
- SampleTypes/TestPurposes: синий edit-button как в таблицах; empty через `TableEmptyState`.

#### §129. SampleType/TestPurpose — scope lab/dept + порядок полей формы (09.09.2026)

**Сделано:**

- Backend: `laboratory_id` / `department_id`, unique в scope, `enforce_crud_access` со scope, seed по lab/dept.
- Frontend: Lab→Dept карточки, nested routes, create с lab/dept; форма пробы грузит опции в scope.
- Порядок полей: после места отбора — скважина/режим, затем тип/цель и новые поля.

#### §128. Filter options в Sample/model + create_sample без двойного require (08.09.2026)

**Сделано:**

- `useSamplesTableFilterOptions`: `useSampleTypesList` / `useTestObjectNames` через `@x`; filter-row только props.
- `create_sample` api: `return await create_sample(...)` — re-fetch остаётся в service.

#### §127. Аудит SampleType/TestPurpose/строки на пробе (08.09.2026)

**Сделано:**

- `schemas/__init__.__all__`: `SampleType*` / `TestPurpose*` (синхрон с импортами, как WellMode).
- Filter-row: `SampleType/@x/Sample` вместо прямого импорта entity.
- Help 1.0.6: шаг админа «Справочники» — типы проб и цели испытаний.
- Миграция `c3d4e5f6a7b8` downgrade: откат `phone` из `sampling_locations.visible_fields`.

**WONT_FIX / не нарушение:**

- Новые поля проб не дописываются в `samples.visible_fields` существующих ролей — требование: у существующих **false**.
- `useQuery` в filter-row / двойной require create sample — закрыты в §128.

#### §126. Тип пробы и цель испытаний — строки на пробе, не FK (08.09.2026)

**Сделано:**

- В пробе снова `sample_type` / `test_purpose` как `String` (как `mode` у режимов скважин); справочники остаются отдельно для выбора.
- Миграция `c3d4e5f6a7b8`: без `sample_type_id` / `test_purpose_id`; колонка `sample_type` расширена до 255; добавлен `test_purpose`.
- Форма: Select value = название из справочника, не id.

#### §125. Frontend: форма пробы, телефон филиала, wiring справочников (08.09.2026)

**Сделано:**

- Sample API-типы и новые опциональные поля; удалён `getSampleTypes` / `sampleKeys.types` (выбор из entity-справочников).
- Create/Edit SampleModal + фильтр таблицы: `useSampleTypesList` / `useTestPurposesList`, даты `YYYY-MM-DD`.
- RolePermissionsPanel: CRUD `sample_types` / `test_purposes`; `SAMPLING_LOCATION_OPTIONAL_FIELDS` (телефон); merge `sampling_locations.visible_fields`.
- BranchFormFields `showPhone`; gating на местах отбора; admin-терминология `ADMIN_SAMPLING_TERMINOLOGY_LABEL`.
- `keepPrevious=false` при смене филиала в SamplingLocationsPanelQueries; z-index sidebar / role-nav; Help 1.0.6 и README.

---

## 18.09.2026

### Backend / Frontend

#### §134. Филиалы — ACL как у мест отбора; права роли UI (18.09.2026)

**Сделано (фикс):**

- `api/branch.py`: create/update/delete проверяют `enforce_crud_access(..., "sampling_locations", ...)`, а не `enforce_lab_management_access` — иначе лаборант с CRUD мест отбора получал 403 на `/api/branches/`.
- `RolePermissionsPanel`: у протоколов и мест отбора сначала поля (`visible_fields`), потом действия; при снятии вкладки связанные CRUD и `visible_fields` сбрасываются.
- README: Sample/Branch/права с учётом переноса `customer_activity_place` и сброса прав при отключении вкладки.

**Связанные фичи той же волны (детали в FEATURES.md):** `indicators_count` в `visible_fields` (дефолт вкл.); `customer_activity_place` на филиал + миграция `f6a7b8c9d0e1`; колонки таблицы проб по `visible_fields`; подсказки справочников.

---

## 21.09.2026

### Frontend

#### §135. Аудит подсказок: Popover, FSD, мёртвый API (21.09.2026)

**Сделано:**

- A1: `DictionarySourceHint` со ссылкой — через `shared/ui/Popover` (документация Ant Design: Tooltip без operations; Popover — для ссылок). `FormField` / `FormItem`: строка → Tooltip, ReactNode → Popover; то же в `ResearchMethodFormFields`.
- A3: `DICTIONARY_PAGE_HINTS` / `getSamplingLocationsPageHint` перенесены из `shared/lib` в `entities/Role/lib/dictionaryPageHints.ts`; виджеты импортируют через public API Role.
- A4: убраны неиспользуемые реэкспорты `DICTIONARY_SOURCES` / `buildDictionarySourcePath` / `canAccessDictionarySource` из `Role/index`; из `Role/@x/Laboratory` убран `DictionarySourceHint`.

**WONT_FIX / не нарушение:**

- A2: у метода исследования поле «Тип пробы» заполняется из каталога объектов испытаний (`useTestObjectSampleTypeOptions`) — `source="test_objects"` корректен, не страница «Типы проб».
- A5: порядок импортов в затронутых файлах — по решению пользователя не трогать.

#### §136. Popover у подсказок FormField/FormItem не открывался (21.09.2026)

**Причина:** `FieldHintTrigger` / `ItemHintTrigger` не пробрасывали `onMouseEnter` / `onMouseLeave` / `ref` на DOM — по FAQ Ant Design кастомный child у `Popover`/`Tooltip` не открывается.

**Исправление:** `forwardRef` + spread props на `<span>` в `FormField` и `FormItem`.

#### §137. Тёмный Popover подсказок (21.09.2026)

**Сделано:** у `shared/ui/Popover` по умолчанию `color={token.colorBgSpotlight}` — тот же тёмный фон, что у Tooltip (токен Ant Design); текст `colorTextLightSolid`; `placement="right"` как у Tooltip; у `DictionarySourceHint` — белый текст (ссылки уже светлые).

---

## Не входило / ждёт решения

- Zod, `!important`, `z-index` — пользователь отклонил предложение.
- Массовый `rem` для типографики и полная сетка отступов — пользователь отклонил предложение, используем px.
- «Толстые» модалки в `features` — **решено оставить** по критерию в §12; перенос в `widgets`/`entities` без compose на `pages` не делать. Повторные аудиты, требующие перенос в `widgets`, отклонять со ссылкой на §12.
- `PermissionsProvider` → `app` — закрыто в §37; Context/хуки/матрица прав остаются в `entities/Role`.
- Публичный внешний контракт URL API не менялся намеренно при переименовании файлов роутеров — любые сдвиги path/query только по отдельному запросу.
- Responsive `max-width` → mobile-first `min-width` — вне скоупа (как массовый `rem`/шкала отступов).
- Массовый разнос `@x` в пользу slots/compose на widget — смена архитектуры §10, не добивка. Точечная чистка неиспользуемых экспортов из `@x` — ок (§19).
- `FormulaKeyboard` остаётся в `entities/Calculation` по §10 (критерий §12 формально один потребитель — не переносить без отдельного решения).
- `RegistrationNumberPicker` остаётся в `entities/Calculation` (§22, то же исключение, что у `FormulaKeyboard`).
- `ExcelEditor` остаётся в `entities/Protocol` (§10 / §22; один feature-потребитель — не переносить без отдельного решения).
- Осознанные `.ant-*` (`UserPicker`, `ProtocolFormFields`) и селектор Modal §7 / `App.css` — не трогать.
- Хвост голых `.anticon` вне исключений — закрыт в §18; новые `.anticon` / `.ant-*` в entities/features/widgets не добавлять (только theme, `shared/ui` или явный комментарий «почему CSS»).
- Хвост мёртвого public API сущностей / лишнего в `@x` / `Menu` — закрыт в §19; добивка реэкспортов `*QueryState` / props / helpers — §20; хвост `*Create` / `*Update` / `*ListParams` / DTO — §21.
- Scoped `.button-wrapper` / `.form-item-container` под своим родителем слайса — осознанный паттерн §7 / §16 / §20; не требовать выноса в props без отдельного решения.
- Повторные аудиты с требованием переноса толстых модалок в `widgets` — отклонять по §12 (см. выше).
- Массовый разнос хардкода `#1890ff` / `#262626` / `#8c8c8c` в токены темы — вне скоупа этой добивки (хвост §3, только по отдельному запросу).
- JWT-логирование в keycloak и `export *` в `entities/*/api/index.ts` — закрыты в §23.
- URL-sync workspace: list-panel — только `useUrlSync`; workspace selection — точечный query (§23); не натягивать `useUrlSync` на master-detail workspace.
- `RefractionTablesPanel`: `selectedMethod` / модалка в state — осознанно без query (deep link не требуется); менять только по отдельному запросу.
- `HelpPage` — `<a>` без `href` у «системы поддержки пользователей» (§24): URL поддержки нет; не добавлять пустую ссылку без адреса от заказчика.
- Хвост §8 `CreateAnimatedAntdIcon` / `preserveCursorPosition` / internal lib barrel `CreateResearchMethodModal` — закрыт в §27.
- Report / Protocol `available` — закрыто в §206: query `include_deleted` (default false); формы протокола запрашивают `true`, редакторы шаблонов — `false` без фильтра на UI.
- Хвост available-шаблонов / `menu` / `useCallback` — закрыт в §28.
- Хвост §32 простой CRUD / мёртвые paginated template-hooks / `expandMenu` sync / пустой `CalculationsWorkspace/lib` — закрыт в §36; enriched protocol/calculation/role/test_object и sample list не трогать без отдельного решения.
- health остаётся тонким handler в api (§29 / §36); не требовать `services.meta` без бизнеса.
- `@IsAuthenticated` в self_check fail — не включать, пока декораторы закомментированы (intentional_do_not_touch); включать только после решения раскомментировать auth на api.
- `utils` → `core.logger` — закрыто в §207: stdlib `logging.getLogger` в utils; self_check и import-linter запрещают любой `core`.
- Single-select фильтры таблиц (например `is_accredited` в Protocols) — без **Ок**/**Отмена**; паттерн §85 только для `mode="multiple"` (как SmartCard).

---

## 22.09.2026

### Backend / Frontend

#### §138. Примечание филиала; порядок полей в форме пробы (22.09.2026)

**Сделано:**

- `branches.note` (nullable String 255) + схемы/service; миграция `a8b9c0d1e2f3` (колонка; у всех ролей `note` нет в `sampling_locations.visible_fields`).
- Право заполнения/показа — `sampling_locations.visible_fields` ключ `note` («Примечание» в правах роли); admin — через `full_admin_permissions`.
- Форма филиала: поле примечание по праву; в селекте пробы `formatBranchDisplay`: при доступе и непустом note — в скобках note, иначе телефон.
- `SampleFormFields`: филиал перед объектом испытаний.
#### §139. Привязка объектов испытаний к филиалам (22.09.2026)

**Сделано:**

- M:N `branch_test_objects`; миграция `b9c0d1e2f3a4` (сидинг: все видимые в scope объекты к существующим филиалам).
- Whitelist: пустые привязки → в пробе по филиалу объектов нет.
- Создание филиала: мультиселект объектов; edit филиала без объектов; отдельная кнопка/модалка «Объекты испытаний» на местах отбора.
- Новый/расширенный по visibility объект — без автопривязки; info-тост с напоминанием.
- Сужение visibility / soft-delete объекта или филиала — чистка связей.
- Форма пробы: при праве на филиал — сначала филиал, затем объекты по привязке; без права на филиал — все по visibility; смена филиала сбрасывает объект.

#### §140. Раскладка мест отбора: филиал → два равноправных списка (22.09.2026)

**Сделано:**

- Вместо `ThreePanel` (ложная вложенность «место → режим»): слева филиалы, справа общая шапка филиала и две симметричные колонки — места отбора и режимы/точки. `ThreePanel` удалён (больше не использовался).

#### §141. Аудит §138–140: B1–B3 (22.09.2026)

**Причина:** чистка связей при сужении visibility жила в association-repo с бизнес-правилом и `select(Branch)`; GET/PUT test-objects повторно вызывали `require_branch_by_id` после ACL в api.

**Исправление (VERIFIED `backend/check.py`):**

- `services/test_object._drop_branch_links_outside_visibility` — решение по `is_visible_in_scope`; `branch_repo.get_branches_by_ids`; association-repo только `get_branch_ids_linked_to_test_object` / `delete_test_object_branch_links_for_branches`.
- GET/PUT `/branches/{id}/test-objects/`: service принимает уже загруженный `branch` (как delete).

---

## 09.11.2026

### Backend

#### §142. ОИС Ен-Яха: показатели без суммирования по пробам (09.11.2026)

**Причина:** в `_build_ois_en_yaha` число показателей суммировалось по всем пробам места отбора (`sum(indicators_count)`), из‑за чего при одинаковом `indicators_count` получалось «показатели × пробы».

**Сделано:** для каждого места отбора — `_build_pok_distribution_lines` (формат `место по N пок M шт`), как в соседних строках отчёта учёта проб.

#### §143. `{measurement_method} {\n}` — перенос скобок в ячейке (09.11.2026)

**Причина:** для текстов вроде «ГОСТ 33 (метод А)» нужен опциональный перенос фрагмента в скобках на новую строку внутри ячейки Excel.

**Сделано:** при наличии служебной метки `{\n}` рядом с `{measurement_method}` — `format_measurement_method_display` переносит `(...)` через `\n`, включает `wrap_text`, правит высоту строки; без `{\n}` текст остаётся в одну строку. Обработка в `_fill_method_row_placeholders` и `_resolve_column_cell_value_sync`.

#### §144. Пробел после «±» в `{measurement_error}` (09.11.2026)

**Причина:** в ячейке `{result} {measurement_error}` могло получиться `125 ±2` без пробела после знака.

**Сделано:** `format_measurement_error_value` всегда нормализует к `± N` (и если в значении уже был `±`/`± `).

#### §145. Перенос норм НД при замене метода исследования (09.11.2026)

**Причина:** при редактировании метод создавался с новым `id`, а `nd_norms.method_data[].method_id` оставался на старой (удалённой) версии.

**Сделано:** `POST /research-methods/{id}/replace/` — создание новой версии, `remap_nd_norm_method_ids`, обновление группы, soft-delete старого; фронт `useReplaceResearchMethod` ходит в один эндпоинт и инвалидирует `ndNormKeys`.

#### §147. Перепривязка норм НД через soft-delete + create (09.11.2026)

**Причина:** при смене `method_id` нельзя править старую норму на месте — нужна новая версия записи.

**Сделано:** `remap_nd_norm_method_ids` и скрипт `remap_nd_norm_methods.py` — soft-delete старой нормы и создание новой с обновлённым `method_data`.

#### §148. Приоритет сходимости: absence/traces выше custom (09.11.2026)

**Причина:** при одновременном срабатывании `absence` и `custom` (массовая доля воды: V₀=0 и Xср≤0,03) отдавался текст custom вместо «отсутствие».

**Сделано:** в `evaluate_convergence` порядок `absence → traces → custom → unsatisfactory → satisfactory`.

#### §146. Размер шрифта нижнего колонтитула в шаблоне протокола (09.11.2026)

**Причина:** размер `&11` был захардкожен в генераторе; нужен настраиваемый параметр шаблона.

**Сделано:** `protocol_templates.footer_font_size` (миграция `c0d1e2f3a4b5`, server_default 11 для существующих); Create/Update/Response; копирование при новой версии Excel; генератор берёт размер из шаблона; UI в модалке шаблона (создание и редактирование), по умолчанию 11.

#### §149. Auth: Keycloak JS → APISIX session cookie + SelfSigned DEV (09.11.2026)

**Причина:** требования ФСТЭК — SPA не хранит и не передаёт JWT; токены на стороне APISIX (HttpOnly session cookie). Локально session cookie cross-origin не работает.

**Сделано:**

- **Backend:** две схемы JWT в `verify_token` — Keycloak (RS256) и SelfSigned (HS256); `POST /api/auth/generate-token/`; env `JWT_SELF_SIGNED_SECRET` / `JWT_SELF_SIGNED_ISSUER`.
- **Frontend PROD** (`VITE_DEV !== '3'`, хост **`app.gdu.ru`**): `withCredentials`, без Bearer; 401 → `/auth/login?return_to=...` (общий Auth Service на `app.gdu.ru`).
- **Frontend DEV** (`VITE_DEV=3`, localhost): самописный Bearer в `localStorage`, экран `DevAuthGate`, без `keycloak-js`.
- Удалены `shared/lib/keycloak`, `useKeycloak`, `silent-check-sso.html`, зависимость `keycloak-js`.
- ФИО из `GET /api/me/`.

**Решение по хосту:** продуктив только `app.gdu.ru`. На `itc-fhi-dev` `/auth` нет (404) — не целевой хост.

#### §150. Убран mock-токен, включён `@IsAuthenticated` (10.11.2026)

**Причина:** при SelfSigned DEV-токене mock больше не нужен; без auth на api защита токена бесполезна.

**Сделано:**

- `verify_token`: без mock; нет/битый токен → **401**; без подмешивания fake `hashSnils`/`fullName`.
- Раскомментированы все `@IsAuthenticated` (135) + импорт `core.auth_decorators` в api-модулях.
- `POST /api/auth/generate-token/` без `@IsAuthenticated` (публичный выпуск DEV-токена).
- `/api/health/` и индекс `/api/` без декоратора.

**Не входило / ждёт решения:** строгая проверка подписи/exp Keycloak JWT (`verify_signature`/`verify_exp`); ограничение `generate-token` только DEBUG; роуты APISIX на `app.gdu.ru`.

#### §151. DevAuthGate: автовыпуск токена без формы (10.11.2026)

**Сделано:** при `VITE_DEV=3` без токена — автовызов `generate-token` с дефолтами (`dev.user` / admin / hashSnils); форма убрана; при ошибке — кнопка «Повторить».

#### §152. Убрана кнопка выхода из SideBar (10.11.2026)

**Сделано:** удалены `onLogout` в SideBar/AppLayout и неиспользуемый `redirectToLogout`.

#### §153. Auth: фабрика ключей /me + анти-цикл DEV login (10.11.2026)

**Сделано:**
- `authKeys.me()` вместо строкового `['auth', 'me']`.
- После DEV 401 — `devLoginBlock` в sessionStorage: автовыпуск не крутится в reload-цикле, только «Повторить».
- 401 на `generate-token` не вызывает reload.
- §149: убрана устаревшая формулировка про logout в SideBar.

**WONT_FIX (решение пользователя):** слабая проверка Keycloak JWT (`verify_signature`/`verify_exp` выкл.) — отложено.

#### §154. Auth: BFF Keycloak OIDC + cookie-сессия (как OfficeGymnastics) (16.11.2026)

**Причина:** перенести в Laborant ту же схему, что в OfficeGymnastics: SPA не держит JWT; бэкенд — BFF с Authorization Code, userinfo → signed cookie-сессия.

**Сделано:**

- **Backend:** `SessionMiddleware` + `core/bff_session.py`, `core/oidc_client.py`, `services/auth_bff.py`; эндпоинты `GET /api/auth/login`, `/callback`, `POST /logout`, `POST /dev-login`; `generate-token` только при `DEBUG`; `verify_token` сначала cookie-сессия, затем Bearer; RS256 с проверкой подписи и `exp` (как в OG).
- **Env:** `SESSION_*`, `OIDC_*`; cookie `laborant_bff_session`; `itsdangerous` в requirements.
- **Frontend:** единый axios с `withCredentials`; Vite proxy `/api`; `DevAuthGate` → `/api/auth/dev-login`; bootstrap 401 → DevAuthGate (DEV) / OIDC login (PROD); `AccessDeniedPage` + анти-цикл редиректа; убран JWT из `localStorage`.
- `isLocalDev` = `import.meta.env.DEV` (без `VITE_DEV=3` — иначе `.env` зашивает DEV в Docker-сборку).

**Не входило / ждёт решения:** реальные `OIDC_CLIENT_ID` / `OIDC_CLIENT_SECRET` / `OIDC_REDIRECT_URI` в проде; RP-initiated logout через Keycloak `end_session_endpoint`. Silent refresh — закрыт в §159.

#### §155. Docker: один контейнер API+SPA, порт 8012 (16.11.2026)

**Причина:** деплой Laborant на app.gdu.ru/dev/laborant по той же схеме, что OfficeGymnastics, без суффикса `-prod`.

**Сделано:**

- Каталог `docker/`: `Dockerfile`, `docker-compose.yml`, `docker-compose-linux.yml`, `build.sh`, `run.sh`, `root.crt`, `.env` (VITE_*).
- Хост-порт **8012** → 8000; image `laborant/laborant_fastapi`; `--root-path /dev/laborant`.
- Backend: `frontend_static.py` + `StripPublicPathPrefixMiddleware` (`/dev/laborant`).
- Frontend: `VITE_BASE_PATH` в Vite `base`, `BrowserRouter` basename из `BASE_URL`.
- Корневой `.dockerignore`.

#### §156. Публичный путь /dev/fhi и Harbor laborant_itc (17.11.2026)

**Причина:** в §155 ошибочно стояли `/dev/laborant` и проект Harbor `laborant`; фактический адрес — `app.gdu.ru/dev/fhi`, образ — `laborant_itc`.

**Сделано:**

- `PUBLIC_PATH_PREFIX` / `--root-path` / `VITE_API_URL` / `VITE_BASE_PATH` → `/dev/fhi`.
- Image: `harbor.gd-urengoy.gazprom.ru/laborant_itc/laborant_fastapi:latest`.
- `OIDC_REDIRECT_URI` в `.env.example` → `.../dev/fhi/api/auth/callback`.

#### §157. Роли из IDM по hashSnils (17.11.2026)

**Причина:** `appRoleName` больше не приходит в токене/сессии в проде; источник — IDM `GET {IDM_API_URL}/api/v1/Users/{appId}/user-roles?hashSnils=...`.

**Сделано:**

- `core/idm_client.py` + клиент в `http_clients.py` (`IDM_API_URL`, `IDM_APP_ID=1040`).
- `resolve_user_permissions`: PROD → IDM → `appRoleName`; DEBUG → роли из DevAuthGate (`access_groups`).
- Склейка нескольких ролей и admin — без изменений логики.
- Env: `IDM_API_URL`, `IDM_APP_ID` в `.env` / `.env.example`.

#### §158. Claims Keycloak: username / hsnils / ФИО из частей (17.11.2026)

**Причина:** в userinfo приходят `username`, `hsnils`, `last_name`/`first_name`/`middle_name`; `email`, `personnelNumber`, `departmentNumber` не нужны.

**Сделано:**

- `normalize_oidc_user_claims`: `username` → `preferred_username`, `hsnils` → `hashSnils`, ФИО = `last_name first_name middle_name`.
- Внутренний shape сессии без изменений; роли по-прежнему из IDM.
- `/api/me/` не отдает personnel/department/email из сессии OIDC.

#### §159. BFF silent refresh через Keycloak (20.11.2026)

**Причина:** на сервере TTL access (~5 мин) сбрасывал cookie-сессию без refresh → 401 → полный редирект на IdP → `LoadingPage`. Локально DEV TTL 8ч, поэтому баг не проявлялся. Голое увеличение TTL без проверки IdP опасно для уволенных.

**Сделано:**

- OIDC callback пишет зашифрованный `refresh_token` в cookie-сессию (`bff_rt`, Fernet от `SESSION_SECRET`); access JWT по-прежнему не кладем.
- `resolve_session_user`: за минуту до exp access — silent `refresh_token` + проверка `userinfo`; успех → новый TTL; отказ IdP (в т.ч. disabled) → сброс сессии → 401.
- Lock по username против гонки параллельных refresh; ротация refresh из ответа Keycloak.
- Cookie-сессия по-прежнему ограничена `SESSION_MAX_AGE_SECONDS` (8ч).

**Не входило / ждёт решения:** серверное хранилище refresh при слишком большом токене для cookie; RP-initiated logout.

---

## 23.11.2026

### Backend

#### §160. УМТСиК: фикстуры методов и цепочки как в xlsx (23.11.2026)

**Причина:** типовые методы лаборатории УМТСиК должны повторять «Формулы для расчета.xlsx», а не упрощённый ввод «уже готовых итогов».

**Сделано:**

- Фикстуры `backend/research_methods_fixtures/umtsik/typical/` (плотности, вязкость, МП, воды, сера, ТЗ/ТП, ФС и др.; без «Внешнего вида» / ТУ).
- **МП:** три взвешивания m1/m2, m3/m4 → mпр, X по последним m1c/m2c.
- **Вязкость:** два замера времени на вискозиметр → среднее T → ν=C·T·1,0017 → среднее двух ν.
- **Плотность 18995:** t1/t2/Пt + ρ; в протокол — среднее ρ.
- **Плотность 51069:** полная цепочка tср → ρнабл/ρтабл → к → ρ15 → мениск → среднее.
- **Плотность 3900:** без смены логики (уже была цепочка с pt/p2 из таблицы).
- **ФС ДГКЛ / бензин / ДТ / КГС:** тетрадь ввода + `services/calculation/fractional_umtsik.py`; Pатм в кПа; Пt; поправка табл. 3 `(101,3−P)·k`; округление температур до 0,5 °C; у ДТ «до 360 °C» в протоколе = выход (как в xlsx).
- Диспетчер: конденсат/нефть — прежние `calculate_fractional_condensate` / `calculate_fractional_oil` (мм рт. ст., без тетради УМТСиК).

**Не входило / ждёт решения:** перезаливка живых карточек методов в БД из фикстур; отдельный UI-грид тетради (сейчас поля карточек); ТВОТ/ТВЗТ/ВКЩ/сера·0,84/ПТФ — по ответам лаборатории; полный журнал промежуточных точек ФС только как поля метода, без отдельной таблицы на экране.

---

## 02.12.2026

### Backend

#### §161. BFF-сессия в PostgreSQL + revoke в Keycloak (02.12.2026)

**Причина:** offline refresh не влезал в cookie → silent refresh срывался → повторные login плодили offline-сессии Keycloak (~30 дней); logout не отзывал refresh.

**Сделано:**

- Таблица `bff_sessions` (модель + Alembic `d1e2f3a4b5c6`): claims, access TTL, зашифрованный refresh, oidc_state/return_to, абсолютный `session_expires_at`.
- Cookie SessionMiddleware хранит только `sid`; содержимое сессии — в БД.
- Silent refresh через отдельную транзакцию `run_isolated` (не зависит от rollback `get_db`); при продлении — `SELECT FOR UPDATE`, повторная проверка TTL после ожидания lock.
- `revoke_refresh_token` (RFC 7009) при logout, новом login и сбросе протухшей/битой сессии.
- `get_current_user` перенесён в `core/deps.py` (BFF-сессия → Bearer).
- import-linter: ignore `core.deps -> services.bff_session`; `repositories.bff_session` в independence.

**Не входило / ждёт решения:** периодическая GC просроченных строк `bff_sessions`; RP-initiated logout через `end_session_endpoint` (браузерный SSO); отказ от `offline_access`.

**Перед выкладкой:** `alembic upgrade head` (миграция `d1e2f3a4b5c6`).

---

## 03.12.2026

### Backend

#### §162. Уникальность номера акта отбора — scope lab/dept (03.12.2026)

**Причина:** номер акта отбора не должен быть глобально уникальным по всем лабораториям; конфликт только в связке `laboratory_id` / `department_id`.

**Сделано:**

- `exists_protocol_by_sampling_act` фильтрует по лаборатории и подразделению (`department_id IS NULL` — отдельный scope).
- Создание и обновление протокола передают эффективный lab/dept; при смене lab/dept номер акта тоже перепроверяется.
- Текст конфликта уточнён: «…уже существует в этой лаборатории и подразделении».

**Не входило / ждёт решения:** UNIQUE-ограничение в БД (сейчас только проверка в service, как у типов проб / целей).

#### §163. Settings: KEYCLOAK URL обязателен только вне DEBUG (03.12.2026)

**Причина:** при локальном `DEBUG=True` не требовать Keycloak URL; OIDC-поля не нужно очищать ради DEV — пустые только если OIDC login не нужен.

**Сделано:**

- `KEYCLOAK_PUBLIC_KEY_URL` и `CERT_PATH` — default `""`; при `DEBUG=False` URL Keycloak обязателен (`model_validator`).
- Комментарии в `config.py` / `.env.example`: OIDC при DEBUG можно оставить заполненными; `IDM_*` / `HR_API_URL` без изменений (как были).
- `get_public_key`: явная 503, если URL пустой (без запроса в никуда).

**Не входило / ждёт решения:** сделать `IDM_*` / `HR_API_URL` optional при DEBUG.

#### §164. УМТСиК: ТВЗТ погрешность 3 °C, ПТФ по ответу лаборатории (03.12.2026)

**Причина:** ответы УМТСиК — у ТВЗТ постоянная погрешность 3 °C (не 2); по ПТФ: среднее двух параллелей, r = 1 °C, в протокол ±2 °C.

**Сделано:**

- `12_flash_closed.json`: `measurement_error` `2` → `3`.
- `05_cfpp.json`: погрешность `2`, `r = 1`, сходимость через `r`, `card_index` параллелей 1 и 2.

**Не входило / ждёт решения:** подтверждение по сере `r·0,84` у лаборатории (формулировка с п. 10.1.1 ГОСТ Р 51947).

#### §165. УМТСиК: ТВОТ/ТВЗТ авто и ручной (03.12.2026)

**Причина:** лаборатория: автомат — поправка в приборе; ручной — учитывать давление. Одна карточка без P не покрывала ручной метод.

**Сделано:**

- `11_flash_open` / `12_flash_closed` — «(автомат)», только две температуры с прибора; ТВЗТ погрешность 3 °C.
- `27_flash_open_manual` — td₁/td₂/P, Δt по ГОСТ 4333 (формула/таблица), среднее приведённых.
- `28_flash_closed_manual` — td₁/td₂/P, Δt = ((101,3−P)/3,3)·0,9 по ГОСТ 6356-2025, среднее приведённых.

**Не входило / ждёт решения:** ответ лаборатории по сере (r vs r·0,84); перезаливка карточек в БД из фикстур.

#### §166. УМТСиК: нумерация фикстур 01–28 (03.12.2026)

**Причина:** после добавления ручных ТВОТ/ТВЗТ и ПТФ номера разъехались (дыра на 03, ручные в конце).

**Сделано:** порядок по общей таблице xlsx: `03_pour_point` восстановлен; ТВОТ/ТВЗТ руч→авт как `11–14`; медь/кислотность/…/ФС сдвинуты до `28_fs_kgs`.

**Не входило / ждёт решения:** перезаливка в БД.

#### §167. УМТСиК: Внешний вид + нумерация 01–31 (03.12.2026)

**Причина:** в общей таблице три «Внешний вид» (метанол / ДГКЛ по ТУ / бензин) не были в фикстурах; после добавления нужна сквозная нумерация.

**Сделано:**

- `10_appearance_methanol`, `22_appearance_dgkl` (ТУ 19.20.23-009-97152834-2016), `23_appearance_gasoline` — качественный ввод `X=0/1` → текст в протокол (как смешиваемость/загрязнения).
- Перенумерация всего каталога umtsik/typical: **01–31** (ФС → 28–31).

**Не входило / ждёт решения:** перезаливка в БД; полный текст ТУ в docs (локальный документ предприятия).

#### §168. УМТСиК: ФС в non-typical (03.12.2026)

**Причина:** как в ИЛНиНМ (`ilninm/non-typical`), методы со специальным кодом расчёта не держать в `typical`.

**Сделано:**

- `28–31_fs_*.json` перенесены в `umtsik/non-typical/` без номера: `fs_dgkl`, `fs_gasoline`, `fs_diesel`, `fs_kgs`.
- `umtsik/typical/` — сквозная нумерация **01–27** (ФС убраны).
- `FIXTURE_SUBDIR_LABELS`: `typical` → «Типовые методы расчёта» (общий список prefill); `non-typical` — «Методы расчёта с особой логикой».
- Обновлены `FEATURES.md`, `docs/06-normy/metody/non-typical-fs_light.md`.

**Не входило / ждёт решения:** перезаливка карточек в БД из фикстур.

#### §185. ФС УМТСиК: целые температуры как N,0 (04.12.2026)

**Причина:** в xlsx после `MROUND(..., 0,5)` целые пишутся с одним знаком (152,0), у нас обрезалось до 152.

**Сделано:** `_format_temp_str(half_degree=True)` и `roundValueForUmtsikFractional` — всегда один десятичный знак.

**Не входило / ждёт решения:** —

#### §184. ФС УМТСиК: отображение температур с шагом 0,5 (04.12.2026)

**Причина:** карточка результата и таблица расчётов гнали все не-нефтяные ФС через `roundValueForCondensateFractional` (`Math.round`), поэтому 131,5 (xlsx / бэкенд) становилось 132.

**Сделано:** отдельные `isFractionalCondensateMethod` / `isFractionalUmtsikMethod` и `roundValueForUmtsikFractional` (шаг 0,5 без `Math.round`); ветки в `CalculationResultCard` и `tableUtils`.

**Не входило / ждёт решения:** —

#### §183. Округление итога по значащим цифрам погрешности (04.12.2026)

**Причина:** Карл Фишер (xlsx): «две значащие цифры в погрешности» → `0,0343±0,0051`, а не `0,034±0,005`.

**Сделано:**
- тип `error_significant` у метода: сначала N значащих у погрешности, итог — с тем же числом знаков после запятой;
- миграция CHECK; UI выбора округления; `31_water_karl_fischer` переведён на этот тип (N=2).

#### §182. УМТСиК: ДНП — с/без воспроизводимости + нумерация 01–34 (04.12.2026)

**Причина:** в xlsx сверка с ЗПКТ (R = 2,4 / 4,9 по диапазону).

**Сделано:** `27` без R, `28` с `Pзав` и полем `R`; группа «Давление насыщенных паров»; хвост каталога → **29–34**.

#### §181. УМТСиК: ВКЩ — пока как в фикстуре, ждём ответ лаборатории (04.12.2026)

**Статус:** закрыто в §188 — ответ лаборатории + сверка с xlsx.

#### §180. УМТСиК: кислотность — параллели на знак точнее итога (04.12.2026)

**Причина:** при округлении X₁/X₂ до 2 знаков до среднего пример xlsx давал 0,34 вместо 0,33.

**Сделано:** `24_acidity` — у X₁/X₂ `rounding_decimal: 3` (как в проверке r: 0,347 / 0,320); итог в протокол по-прежнему 2 знака.

#### §179. УМТСиК: ТВЗТ — 4 конфигурации + нумерация 01–33 (04.12.2026)

**Причина:** в xlsx для ТВЗТ ручного есть сверка с ЗПКТ (R = 2 °C); нужны пары ручной/автомат с R и без.

**Сделано:**
- `18–21_flash_closed_*` — ручной/автомат × без R / с `tзав` (`|Xср−tзав|≤2` / `|Tср−tзав|≤2` вместе с r); погрешность протокола **±3**.
- Каталог typical: медь…загрязнения → **22–33**.

#### §178. УМТСиК: ТВОТ/ТВЗТ ручной — поправка на термометр Пt (04.12.2026)

**Причина:** в xlsx `Тс = td + Пt + поправка на давление`; без Пt среднее уходило на 1 °C (260 вместо 259).

**Сделано:** `16_flash_open_manual` и `18_flash_closed_manual` — ввод `Пt₁`/`Пt₂`, `X = td+Пt+Δt`.

**Уточнение (§179+):** погрешность ТВЗТ в протоколе **±3** (не ±2 из примечания xlsx).

#### §177. УМТСиК: плотность 3900 — 4 конфигурации + нумерация 01–31 (03.12.2026)

**Причина:** в xlsx отдельно нормы для прозрачного/непрозрачного и сверка с ЗПКТ (R).

**Сделано:**
- `01–04_density_3900_*` — прозрачный/непрозрачный × без R / с `ρзав` (r/R/Δ: 0,5/1,2/0,8 и 0,6/1,5/1,1).
- Остальной каталог typical сдвинут: вода…загрязнения → **05–31**.

#### §176. Подпись метода в группе: аббревиатуры без понижения регистра (03.12.2026)

**Причина:** «Массовая доля нефти» + «ПКЖ» становилось «… пКЖ».

**Сделано:** общий `formatGroupedMethodDisplayName` — первая буква name понижается только если вторая не заглавная буква; prefill, список методов лаборатории, опции оборудования.

#### §175. УМТСиК: пороги до округления итога (средние/промежуточные) (03.12.2026)

**Причина:** у многих методов среднее для «следы / менее / отсутствие» и сходимости наследовало округление протокола (как у смол до правки).

**Сделано:** `use_result_rounding: false` и свой шаг точнее итога у средних/связанных полей в воде, сере, кислотности, кисл. числе, ДНП, Фишере, вспышках, вязкости, плотностях, ВКЩ, ТЗ/ТП/ПТФ; у плотностей убран мёртвый `use_result_rounding: true`.

**Не входило / ждёт решения:** перезаливка методов в БД; у Карл Фишера отдельная схема «2 значащие в погрешности» vs знаки результата.

#### §174. УМТСиК: МП по xlsx целиком (03.12.2026)

**Причина:** пороги и округление среднего ломали шкалу 0,00xx %; «отсутствие» было строго `<0,005`; полоса r «до 0,01» не покрывала пример с «отсутствием».

**Сделано:** `09_mechanical_impurities.json` — `Xср`/`r`/`Δ` без округления итога метода на порогах (4 знака); `Xср<=0.005` → отсутствие; `Xср>1` → «более 1,0»; Δ 0,0035/0,0071/0,014; rл=r·0,84 на полосах таблицы включая «до 0,01»; итог в протокол — **2 значащие цифры** (`significant`, как ГОСТ 6370 п. 9.2).

**Не входило / ждёт решения:** перезаливка метода в БД.

#### §173. УМТСиК: смолы — порог «менее 1» до округления итога (03.12.2026)

**Причина:** по xlsx при среднем &lt; 1 в протокол «менее 1» без погрешности; `Xср` брал округление метода (0 знаков), 0,7 → 1 и уходил в ветку 1…10 (`1±1`). Строка «Результат: 1±1» в xlsx — от второго набора масс, не от примера 0,8/0,6.

**Сделано:** у `Xср` (и `r`/`Δ`) `use_result_rounding: false`, у среднего 1 знак — пороги `<1` / `>10` считаются до округления итога в целые.

**Не входило / ждёт решения:** перезаливка метода в БД.

#### §172. УМТСиК: вязкость с проверкой воспроизводимости + нумерация 01–28 (03.12.2026)

**Причина:** в xlsx для вязкости отдельно расписана сверка с ЗПКТ; нужна вторая заготовка рядом с обычной (только r = 0,35 %).

**Сделано:**

- `06_viscosity.json` — группа «Вязкость кинематическая», вариант «Без проверки воспроизводимости».
- `07_viscosity_reproducibility.json` — тот же расчёт + ввод `νзав` (карточка 3) и условия r + R; порог R — `((νср+νзав)/2)·0,72 %` (как численный пример в xlsx ≈ 0,011, не сумма·0,72 %).
- Сдвиг бывших `07–27` → `08–28`.

**Не входило / ждёт решения:** перезаливка методов в БД из фикстур; показ обоих шагов `и` в UI проверки повторяемости (сейчас для `and` выводится только последнее условие).

#### §171. SideBar: плавное сворачивание основной колонки (03.12.2026)

**Причина:** подменю (`level-1`) выезжало через `transform` 0.28s, а ширина основной колонки менялась без transition — скачок.

**Сделано:** у `.sidebar-wrapper` transition `width` / `min-width` / `max-width` 0.28s ease-out (как у подменю); на главной — `left` 0.28s и `220px` вместо устаревших `200px`.

**Не входило / ждёт решения:** —

#### §170. УМТСиК: описания полей «для первой/второй параллели» (03.12.2026)

**Причина:** в фикстурах УМТСиК было «…, параллель 1/2»; в ИЛНиНМ 26th — «… для первой/второй параллели».

**Сделано:** во всех `umtsik/typical` и `umtsik/non-typical` заменено на формулировку как в 26th; примеры в `docs/11-primery` приведены к тому же виду.

**Не входило / ждёт решения:** перезаливка методов в БД из фикстур; у ФС у первой параллели короткие подписи без суффикса (как было) — не трогали.

#### §169. Prefill TreeSelect: antd Tooltip вместо нативного title (03.12.2026)

**Причина:** в «Готовые конфигурации» при наведении на метод показывался системный HTML-tooltip (строковый `title` узла TreeSelect).

**Сделано:**

- Подписи узлов через `treeNodeTitleFields` + `@/shared/ui/Tooltip`; строка в `label` для поиска и отображения выбранного.
- `treeNodeFilterProp` / `treeNodeLabelProp` → `label`.
- Shared Tooltip: при явных `children` — нейтральный `tooltip-trigger` (без стилей иконки-подсказки).

**Не входило / ждёт решения:** такой же приём в других TreeSelect/Select проекта, если появятся нативные title.

#### §186. Аудит хвостов + погрешности ФС УМТСиК (04.12.2026)

**Причина:** OPEN после ревью: мёртвый `FRACTIONAL_METHOD_NAMES`; нет fail-fast для `error_significant`; `formatFractionalError` без хелперов/УМТСиК; у ФС УМТСиК в протоколе нужны ± (r/2,77×1,96 и фиксированные объёмы), в программе было `-`.

**Сделано:**

- Удалён неиспользуемый `FRACTIONAL_METHOD_NAMES`.
- `ResearchMethodCreate` / `Update`: при `rounding_type=error_significant` обязателен `measurement_error` fixed/formula со значением.
- `utils/calculation/fractional_umtsik_errors.py` + экспорт и таблица расчётов: погрешности ДГКЛ/бензин/ДТ/КГС; конденсат через `isFractionalCondensateMethod`.

**WONT_FIX:** `transition: all` в `CalculationResultCard.css` (исключение пользователя); ужесточение Keycloak JWT (прежнее решение пользователя).

**Не входило / ждёт решения:** перезаливка методов в БД. Карты погрешностей ФС → единый API — закрыто в §208.

#### §187. Кнопка «Сформировать» без шаблона протокола (04.12.2026)

**Причина:** без выбранного шаблона кнопка скрывалась — лаборанты не понимали, почему нельзя сформировать протокол.

**Сделано:** при наличии расчётов кнопка всегда видна; без `protocol_template_id` — `disabled` + Tooltip «Не выбран шаблон протокола».

**Не входило / ждёт решения:** —

#### §188. УМТСиК: ВКЩ — отсутствие/наличие по xlsx (04.12.2026)

**Причина:** лаборатория: нужна не «среда» (кислая/щелочная), а отсутствие/наличие; в xlsx — то же.

**Сделано:** `26_wksh` — при `|X₁−X₂|≤r`: 6,0…8,0 → отсутствие; `((Xср<6) or (Xср>8)) and …` → наличие; иначе неудовлетворительно. r=0,2; без погрешности в протоколе. В `engine.py`: подстановка переменных по границам идентификатора (не ломает `or`/`and`); `and`/`or` только вне скобок; `SyntaxError` в ошибках eval шагов.

**Не входило / ждёт решения:** перезаливка метода в БД из фикстуры; показ всех шагов `and` в UI (по-прежнему только последний).

#### §189. Docker: убрана перезапись apt sources (04.12.2026)

**Причина:** сборка падала на `echo … > /etc/apt/sources.list` — в базовом `python:3.11-slim` из Harbor нет `/etc/apt`; `apt-get` в Dockerfile не используется.

**Сделано:** из `docker/Dockerfile` (стадии builder и final) удалены `rm`/`echo` для `/etc/apt/sources.list`.

**Не входило / ждёт решения:** —

#### §190. Docker: пользователь app через Alpine adduser (04.12.2026)

**Причина:** `useradd: not found` — тег `python:3.11-slim` в Harbor фактически Alpine (BusyBox), не Debian slim.

**Сделано:** `addgroup -S app && adduser -S -D -G app -h /home/app app` вместо `useradd`.

**Не входило / ждёт решения:** при желании заменить `FROM` на настоящий Debian `python:3.11-slim` из Harbor (`library/python` и т.п.) и вернуть Debian-команды.

---

## 07.12.2026

### Backend

#### §191. OIDC callback: защита от повторного обмена authorization code (07.12.2026)

**Причина:** двойной `GET /api/auth/callback` с одним `code` (повтор прокси/браузера). Первый обмен успешен, второй даёт `invalid_grant`; Keycloak при replay отвязывает client session — refresh/userinfo уже мёртвые. Симптом: «Обмен authorization code не удался» ↔ AccessDenied ↔ «Повторить вход» по кругу.

**Сделано:**

- `claim_pending_oidc`: `SELECT FOR UPDATE`, снятие `oidc_state` до HTTP к IdP; параллельный callback ждёт готовую сессию и редиректит без второго exchange.
- При ошибке обмена — удаление pending-сессии и cookie.
- В лог обмена — тело ответа Keycloak (до 500 символов).

**Не входило / ждёт решения:** редирект на SPA при ошибке обмена вместо JSON 400; GC просроченных `bff_sessions`.

#### §192. OIDC callback: не сносить чужой успех + редирект в SPA (07.12.2026)

**Причина:** после §191 первый заход ещё мог показать «обмен не удался» (проигравший параллельный callback / F5 на URL с code), снос сессии убивал уже успешный обмен соседа; JSON 400 оставлял на `/callback`, SPA → AccessDenied вручную.

**Сделано:**

- Перед destroy при ошибке обмена — `get_authenticated_return_to`: если claims уже есть, редирект как при успехе.
- Ошибки callback → 302 в SPA с `?bff_auth=failed` (не JSON); default return_to = `/dev/fhi/`.
- В текст RuntimeError обмена — `error` / `error_description` от Keycloak.
- Frontend: `consumeBffAuthFailedFlag` → сразу AccessDenied + «Повторить вход».

**Не входило / ждёт решения:** GC просроченных `bff_sessions`; разбор конкретного `error_description` из логов Keycloak, если первый обмен всё ещё падает без параллели.

#### §193. OIDC: fallback claims при сбое userinfo (07.12.2026)

**Причина:** обмен `code` уже успешен, но `userinfo` падает (сеть / 401 после replay code) → вход срывается, токены выбрасываются; F5 → «нет pending», AccessDenied, повторный вход ок.

**Сделано:**

- После успешного token exchange: userinfo, при ошибке — claims из `id_token` / access JWT (`decode` без verify, токен только что с IdP).
- Silent refresh больше не требует userinfo — достаточно успешного `refresh_token` grant.
- В лог userinfo — тело ответа (до 500 символов).

**Не входило / ждёт решения:** почему userinfo у Keycloak отдаёт не-200 на первом заходе (отдельная диагностика по логам).

#### §194. Chunk reload после деплоя + soft silent refresh (07.12.2026)

**Причина:** (1) после выкладки `Failed to fetch dynamically imported module` (старый hash chunk) → ErrorBoundary «Упс»; (2) мигание Keycloak на refresh убивало BFF-сессию → 401 Not Authenticated → AccessDenied.

**Сделано:**

- Frontend: `vite:preloadError` + AppErrorBoundary + lazy FillCalculationsModal — один reload при битом chunk.
- Backend: `OidcRefreshRejectedError` (4xx → снос сессии) vs `OidcRefreshTransientError` (сеть/5xx → retry + grace 90s без logout).

**Не входило / ждёт решения:** если refresh стабильно `invalid_grant` — чинить сессию Keycloak / offline_access, не grace.

#### §195. basedpyright: мёртвые ветки + reportUnnecessaryComparison/Unreachable = error (07.12.2026)

**Причина:** в standard-режиме basedpyright помечал `reportUnnecessaryComparison` / `reportUnreachable` как hint; в коде оставались проверки `is None` / ветки после сужения типа (ORM non-optional, `process_cell_markers` → `str`, sort_order всегда resolved).

**Сделано:**

- Убраны лишние сравнения/недостижимые ветки в research, calculation, protocol generator, formatting, template_markers, ilninm_reports, nks.
- В `pyproject.toml`: `reportUnnecessaryComparison = "error"`, `reportUnreachable = "error"`.
- `basedpyright` / `check.py` — 0 ошибок по этим правилам.

**Не входило / ждёт решения:** —

#### §196. UI: без моргания при смене выбора (07.12.2026)


**Причина:** при смене id запрос отдавал `data === undefined` → UI размонтировал панель в Spin / «Выберите…», затем монтировал снова.

**Сделано:**

- Канон: detail/scope-хуки — `placeholderData: keepPreviousData`; полный Spin/LoadingCard/«Выберите…» только без данных; при `isPlaceholderData` не показывать чужие options справочника.
- Hooks: method, protocol/report template, excel section, role, calculation, sample, departments, refraction, test object names, available methods, forLab/lookups.
- CalculationsWorkspace: placeholder «Выберите метод» только при `selectedMethodId == null`.
- Edit Protocol/Report + ExcelEditor: Spin только если нет данных.
- SamplingLocations: keepPrevious обратно; колонка loading без чужого списка.
- LaboratoryManagement / RolePermissions / Refraction / CreateResearchMethod — не схлопывать layout при смене scope.
- Sample Create/Edit: пустые options + loading при placeholder; prefetch мест/режимов по филиалам.

**Не входило / ждёт решения:** —

#### §197. Breadcrumb Admin: клик по лаборатории не на корень LM (07.12.2026)


**Причина:** в AdminWorkspace при подразделении клик по имени лаборатории вёл на `/laboratory-management?...`, а sync URL на LM мог сбросить query → корень «Управление лабораториями». В остальных разделах parent-crumb остаётся на lab-уровне того же раздела.

**Сделано:**

- Клик по лаборатории → `/admin/laboratory/:labId` (уровень admin без подразделения).
- «Управление лабораториями» / Назад → deep-link на подразделения этой лаборатории.
- LM: не затирать deep-link query, пока state не догнал URL.

**Не входило / ждёт решения:** —

#### §198. Экраны 403/404/AccessDenied без сайдбара + кнопка в карточке (07.12.2026)

**Причина:** `/403` и `*` жили внутри `AppLayout` → сайдбар на ошибках; 404 без иллюстрации; «Повторить вход» был под карточкой с `min-height: 100vh` и уезжал вниз при масштабе.

**Сделано:** `/403` и `*` вне layout; 404 через `ErrorCard` + Lottie + «На главную»; actions в `ErrorCard`; AccessDenied — кнопка рядом с текстом.

**Не входило / ждёт решения:** —

#### §199. ErrorCard: лимит Lottie, без overflow на 100% zoom (07.12.2026)

**Причина:** `chemistry-lab` 1920×1080 и `min-height: 100vh` у карточки выталкивали кнопку/анимацию за край; 404 выглядел «кривым».

**Сделано:** анимация в боксе max ~360×280; layout без принудительного 100vh; 404 на той же анимации, что 403; страница `overflow: hidden`.

**Не входило / ждёт решения:** —

#### §200. BFF silent refresh: soft-reject User disabled без мгновенного сноса (08.12.2026)

**Причина:** Keycloak на refresh мог кратко ответить `invalid_grant` / `User disabled`; BFF сразу сносил сессию → 401 и повторный login, хотя через ~1–2 с IdP снова выдавал токены.

**Сделано:**

- `OidcRefreshSoftRejectedError` для `User disabled` / `Account temporarily disabled`.
- 2 доп. попытки refresh с паузой 1 с; при неудаче — однократный grace 120 с (маркер в `oidc_state`), сессия и claims сохраняются.
- Повторный soft-reject после grace → снос сессии как раньше.
- Жёсткий `invalid_grant` без soft-маркеров — без изменений (сразу снос).

**Не входило / ждёт решения:** разбор причины disabled на стороне IdP / федерации.

#### §201. GC просроченных bff_sessions (08.12.2026)

**Причина:** pending без callback и истекшие auth-сессии без повторного запроса с cookie оставались в таблице до ручной очистки.

**Сделано:** `cleanup_expired_sessions` — delete по `session_expires_at` + revoke refresh; вызов при старте API и перед `begin_oidc_login`.

**Не входило / ждёт решения:** отказ от `offline_access` (оставляем при сквозной SSO); `end_session` не делаем.

#### §202. Mid-session 401 → AccessDenied + антишторм login; retry revoke (08.12.2026)

**Причина:** любой API 401 уводил на `/auth/login` (в т.ч. с нескольких вкладок) → лишние authorize/offline sessions; revoke при сбое сети оставлял хвост refresh.

**Сделано:**

- После успешного `/me` — метка `was_authenticated`; mid-session 401 → `signalSessionExpired` + AccessDenied + «Повторить вход», без авто-login.
- Холодный вход без метки — один `redirectToLogin`.
- Lock login в `localStorage` (60 с): вторая вкладка не стартует второй authorize.
- Sync expiry между вкладками через `localStorage` + event.
- Revoke refresh: до 3 попыток с backoff 0.5 / 1 / 2 с.
- AccessDenied: «Повторить вход» disabled при живом login-lock / после клика.

**Не входило / ждёт решения:** ужесточение cold-start lock до `/me` (низкий приоритет).

#### §203. SamplingLocations: без LoadingCard при смене филиала (08.12.2026)

**Причина:** `isPlaceholderData` подменял колонки мест/режимов на `LoadingCard` → моргушка-лоадер при переключении филиалов.

**Сделано:** компактный `Spin` в зоне колонки; чужой placeholder-список в UI не отдаём (пустой массив).

**Не входило / ждёт решения:** —

#### §204. RolePermissions / LaboratoryManagement / Refraction: Spin вместо LoadingCard на placeholder (08.12.2026)

**Причина:** смена роли / лаборатории / scope методов преломления сносила контент в полный `LoadingCard` при `isPlaceholderData`.

**Сделано:** каркас (Layout + NavigationBar) остаётся; в зоне данных — компактный `Spin`.

**Не входило / ждёт решения:** —

#### §205. Admin → «Управление лабораториями» на корень LM (08.12.2026)

**Причина:** breadcrumb и Назад из Admin вели на `?viewMode=departments&laboratoryId=…`, из‑за чего нельзя было открыть список лабораторий с admin-экрана.

**Сделано:** и breadcrumb, и back → `/laboratory-management` без query. Deep-link departments остаётся при выборе лаборатории внутри LM.

**Не входило / ждёт решения:** —

#### §206. available-шаблоны: `include_deleted` в контракте API (08.12.2026)

**Причина:** `/protocol-templates/available/` и `/report-templates/available/` всегда отдавали soft-deleted; редакторы шаблонов резали `!deleted_at` на UI.

**Сделано:**

- Query `include_deleted` (default `false`) на обоих available-эндпоинтах.
- FE: параметр в API / queryKey / hooks; Create/Edit Protocol — `true` (метка «Устаревший»); Edit Protocol/Report Template — `false`, без клиентского фильтра.

**Не входило / ждёт решения:** —

#### §207. utils: логирование через stdlib, без `core.logger` (08.12.2026)

**Причина:** `utils` импортировал `core.logger` (дыра слоя); исключение в self_check.

**Сделано:**

- `utils/date.py`, `fixtures.py`, `calculation/engine.py`, `protocol/template_markers.py` — `logging.getLogger(__name__)`.
- self_check: запрет любого импорта `core` из utils.
- import-linter: `utils` ↛ `core`.
- rules: явный канон логирования в utils; убран пример «utils → logger» как допустимого исключения.

**Не входило / ждёт решения:** —

#### §208. Погрешности ФС: один источник на backend (08.12.2026)

**Причина:** карты ± для фракционного состава дублировались на FE (`formatFractionalError` / `umtsikFractionalErrorForField`) и BE (export / generator / umtsik_errors).

**Сделано:**

- `utils/calculation/fractional_errors.py` — единая сборка карты погрешностей (конденсат / нефть / УМТСиК).
- `CalculateResponse` / `CalculationResponse`: поле `measurement_errors` (считается при ответе, без миграции БД).
- export / protocol generator / fractional calculate / `build_calculation_response` — через общий модуль.
- FE таблица рисует `measurement_errors` из API; клиентские карты УМТСиК/конденсата удалены.

**Не входило / ждёт решения:** —

#### §209. Протоколы: «Сформировать» всегда видна, disabled серый (08.12.2026)

**Причина:** без расчётов кнопка скрывалась; при disabled из‑за `!important` синего оставалась синей.

**Сделано:** кнопка всегда (если передан handler); disabled без расчётов / без шаблона + tooltip; серый disabled в CSS.

**Не входило / ждёт решения:** —

#### §210. AccessDenied: «Повторить вход» не блокируется login-lock (09.12.2026)

**Причина:** после сбоя входа оставались `laborant_bff_login_lock` / `session_expired` / guard; `redirectToLogin` при живом lock молча выходил, кнопка на AccessDenied становилась серой и не запускала authorize. Ручная очистка storage «лечила».

**Сделано:**

- `redirectToLogin({ force: true })` — сброс lock/guard/session_expired и новый login.
- `retryLogin` только `force` (без снятия AccessDenied до ухода со страницы).
- AccessDenied: убрана блокировка кнопки по чужому/своему lock (антишторм остаётся для авто-redirect).

**Не входило / ждёт решения:** —

#### §211. Генератор протокола: дата и «Всего стр.» при неаккредитации (10.12.2026)

**Причина:** при `is_accredited=False` обрезалось всё после `{test_protocol_number}` — пропадали `от {date_protocol}` и `Всего стр. &[Страниц]` в ячейках и нижнем колонтитуле.

**Сделано:** для неаккредитованного убираются только `/07` и `{abbreviation}` после номера; дата и остальной текст шаблона сохраняются.

**Не входило / ждёт решения:** —

#### §212. Auth hardening: admin/open-redirect/scope/HR/PKCE/Bearer/Swagger (10.12.2026)

**Причина:** аудит AUTH-01…09: эскалация admin по подстроке, open redirect, HR без роли, чтение оргструктуры без visibility, Bearer в обход BFF, открытый OpenAPI, без PKCE.

**Сделано:**

- `is_admin_role`: только точное `admin` (case-insensitive).
- `_safe_return_to`: относительный путь или http(s) **того же host**, что у запроса.
- HR `/employees/*`: `UserPermissions` (нужна роль из справочника / IDM).
- List/get лабораторий, подразделений, филиалов, мест отбора, режимов — `require_scope_access` / фильтр по привязкам роли.
- `@IsAuthenticated` на `replace_calculation`.
- OIDC: PKCE S256 (`code_challenge` + `code_verifier` в signed cookie на время login).
- API только BFF-cookie: убран Bearer/`generate-token`/SelfSigned JWT; из settings сняты `JWT_SELF_SIGNED_*`; удалён `services/auth_token.py`; `requests` из requirements.
- `/api/docs` и `/api/openapi.json` только при валидной BFF-сессии (cookie same-origin после входа).

**Не входило / ждёт решения:** idle-timeout BFF-сессии (logout при простое); RP-initiated `end_session`; отказ от `offline_access`.

#### §213. Session theft mitigations: idle / single-session / UA / CSP (10.12.2026)

**Причина:** после AUTH-hardening оставались практические дыры: украденная cookie живёт до абсолютного TTL; XSS без CSP; heartbeat без роли; несколько параллельных BFF-сессий на одного пользователя.

**Сделано:**

- `bff_sessions.last_seen_at` + `user_agent` (миграция `f3a4b5c6d7e8`); `SESSION_IDLE_SECONDS` (по умолчанию 3600).
- Idle: сессия сбрасывается при простое без authenticated-запросов; GC чистит idle вместе с `session_expires_at`.
- Одна живая сессия на `username`: при login/callback/dev-login прочие строки удаляются, refresh отзывается в IdP.
- Лёгкая привязка к User-Agent: mismatch → снос сессии; legacy без UA привязывается при первом запросе.
- `SecurityHeadersMiddleware`: CSP (`script-src 'self'`, для `/api/docs` + `'unsafe-inline'`), `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Permissions-Policy`.
- Анти-XSS: в frontend нет `dangerouslySetInnerHTML` / сырого `innerHTML`.
- `POST /monitoring/presence/heartbeat/`: `UserPermissions` + `access_granted` (как у client-errors).

**Не входило / ждёт решения:** RP-initiated `end_session`; отказ от `offline_access`; кнопка logout в UI.

#### §214. Admin: назад и сайдбар на выбор подразделений (22.12.2026)

**Причина:** из админки подразделения «Назад» вёл на корень `/laboratory-management`; крошка лаборатории открывала `/admin/laboratory/:id`; пункт сайдбара «Управление лабораториями» восстанавливал текущий admin-URL и оставлял экран методов.

**Сделано:**

- «Назад» и крошка лаборатории с экрана подразделения → `?viewMode=departments&laboratoryId=…`.
- Сайдбар с admin подразделения → тот же выбор подразделений; с admin лаборатории без подразделения → корень LM.
- Крошка «Управление лабораториями» по-прежнему открывает список лабораторий.

**Не входило / ждёт решения:** —

#### §215. Протоколы: столбец «Объект испытания» (22.12.2026)

**Причина:** в таблице протоколов не было объекта испытания, хотя он нужен по пробам протокола.

**Сделано:**

- В ответ списка и карточки протокола добавлено поле `test_objects`: уникальные объекты проб через запятую, без повторов.
- Колонка в таблице протоколов с поиском и сортировкой на сервере.

**Не входило / ждёт решения:** —

#### §216. Имя файла аккредитованного протокола (22.12.2026)

**Причина:** при формировании Excel аккредитованного протокола имя файла содержало только хранимый номер, без `/07` и аббревиатуры объекта испытания.

**Сделано:**

- Для аккредитованного протокола файл называется `Протокол_<номер>_07_<аббревиатура>.xlsx`.
- Если аббревиатуры нет — `Протокол_<номер>_07.xlsx`.
- Неаккредитованный протокол по-прежнему `Протокол_<номер>.xlsx`.

**Не входило / ждёт решения:** —

#### §217. Щель между шапкой таблицы и строкой фильтров (22.12.2026)

**Причина:** в таблицах поступлений проб, протоколов, приборов и норм НД строка фильтров в разметке имеет класс `table-filter-row`, а CSS целился в неиспользуемые классы вида `*-table-filter-row`. Из‑за этого не применялись белый фон и `translateY(-1px)`, и при прокрутке в щели между шапкой и фильтрами просвечивали строки таблицы. В объектах испытаний, ролях и мониторинге классы совпадали, щели не было.

**Сделано:**

- Селекторы строки фильтров в CSS таблиц проб, протоколов, приборов и норм НД приведены к фактической разметке `table-filter-row` / `table-filter-cell`.

**Не входило / ждёт решения:** —

#### §218. Поле протокола «Ж/Д цистерны» (22.12.2026)

**Причина:** в протоколе нужно хранить необязательный список номеров железнодорожных цистерн.

**Сделано:**

- В `protocols` добавлена nullable-колонка `railway_tank_cars` типа `Text` (миграция `a4b5c6d7e8f9`).
- Поле опциональное, без ограничения длины. Формат: целые числа от 0 через запятую и пробел, например `1279` или `1279, 1367, 8089`. Пустая строка сохраняется как `None`.
- В модалках создания и редактирования поле стоит перед «Протокол оформил» и показывается по `protocols.visible_fields`.
- У ролей поле по умолчанию выключено; в правах роли появился чекбокс «Ж/Д цистерны». Администратор видит поле всегда.

**Не входило / ждёт решения:** столбец в таблице протоколов и подстановка в Excel не добавлялись.

#### §219. Сворачиваемые блоки в модалке метода исследования (22.12.2026)

**Причина:** форма одиночного метода при заполненных данных становилась слишком длинной, из‑за чего в модалках добавления и редактирования было неудобно ориентироваться.

**Сделано:**

- Секции формы сворачиваются: основные сведения, поля ввода, промежуточные вычисления, формула результата, условия повторяемости, погрешность и округление.
- Карточки переменных и условий повторяемости тоже сворачиваются; в заголовке видно имя или формулу.
- При редактировании и после подстановки готовой конфигурации карточки открываются свёрнутыми. Новая карточка открывается сразу для заполнения.
- Убрана принудительная минимальная высота формы одиночного метода.

**Не входило / ждёт решения:** —

#### §220. Свёрнутые секции и знак равенства в модалке метода (22.12.2026)

**Причина:** после сворачивания форма всё ещё открывалась с раскрытыми секциями, а в заголовке промежуточной переменной стояло двоеточие вместо равенства.

**Сделано:**

- При добавлении и редактировании все секции формы открываются свёрнутыми.
- В заголовке промежуточной переменной формула отделяется знаком `=`.
- После сворачивания секций при повторном открытии промежуточных вычислений и условий повторяемости их дочерние карточки раскрываются.

**Не входило / ждёт решения:** —

#### §221. Свёрнутые карточки внутри секций формы метода (22.12.2026)

**Причина:** при открытии промежуточных вычислений дочерняя карточка сразу раскрывалась, хотя секции и их содержимое должны оставаться свёрнутыми.

**Сделано:**

- Карточки полей ввода, промежуточных переменных и условий повторяемости открываются свёрнутыми.
- Открытие секции больше не раскрывает вложенные карточки.
- «Свернуть всё» сворачивает и секции, и дочерние карточки.
- Новая карточка по-прежнему открывается сразу после добавления.

**Не входило / ждёт решения:** —

#### §222. README: актуальная аутентификация, запуск и поля (22.12.2026)

**Причина:** README описывал JWT/`keycloak-js`, роли из токена, локальный старт через `uvicorn` и только `.env`, а также устаревшее скрытие аккредитационной шапки. Не были отражены более поздние поля, сборки и BFF-сессия.

**Сделано:**

- Аутентификация: Keycloak как IdP, OIDC на backend, BFF cookie-сессия, `DevAuthGate` в `DEBUG`, idle / одна сессия / User-Agent, CSP.
- Роли: в `DEBUG` из BFF-сессии, в продуктиве из IDM по `hashSnils`.
- Локальный backend: `python run.py` и `.env.local`; Alembic и `Settings` — `.env`.
- Frontend: Vite-прокси `/api`, `npm run build` / `build:staging`, SPA из `frontend_dist` в Docker.
- Протоколы: `railway_tank_cars`, колонка `test_objects`, имя аккредитованного файла.
- Шаблон: `footer_font_size`; скрытие шапки по `{accreditation}`.
- Округление результата: `decimal` / `significant` / `error_significant`.
- Проба: `phone`, `added_by`; страница «Помощь»; сущность `BffSession`.

**Не входило / ждёт решения:** —

#### §223. Версия 1.0.8 и новости на странице «Помощь» (22.12.2026)

**Причина:** после поля Ж/Д цистерн и сворачиваемых секций формы метода нужно было поднять версию приложения и показать изменения пользователю.

**Сделано:**

- Версия backend (`pyproject.toml`) и frontend (`package.json`, `package-lock.json`) поднята до `1.0.8`.
- В новостях обновлений на странице «Помощь» добавлены необязательное поле протокола «Ж/Д цистерны» и сворачиваемые секции в модалках метода исследования.

**Не входило / ждёт решения:** —

## 23.12.2026

### Backend

#### §224. УМТСиК: ДНП — образцовые и технические манометры (23.12.2026)

**Причина:** в лаборатории ДНП считают по-разному для образцовых МО и технических МТИ/МТИф; в xlsx для образцовых множитель перевода в кПа — `100`.

**Сделано:**

- `27`/`28` — образцовые без R / с `Pзав`; `P = N×Ц×K×100`, `Ц` в `0,1 МПа`.
- `29`/`30` — технические без R / с `Pзав`; `P = N×K`, `N` в кПа, без цены деления.
- Хвост каталога сдвинут: внешний вид ДГКЛ…загрязнения → **31–36**.

**Не входило / ждёт решения:** перезаливка методов в БД из фикстур.

#### §225. Массовая доля нефти: C₁/C₂ и повторяемость с двумя знаками (23.12.2026)

**Причина:** после расчёта C₁/C₂ выводились без хвостового нуля (`15,3`), в проверке повторяемости числа тоже без фиксированных двух знаков.

**Сделано:** подстановка C₁/C₂ и все числа в шагах повторяемости массовой доли нефти — с двумя знаками после запятой (`15,30`). Расчёт C по-прежнему округляется до одного знака, меняется только отображение.

**Не входило / ждёт решения:** —

## 24.12.2026

### Backend

#### §226. Шаблон отчёта «Результаты НГКС»: CHECK в БД (24.12.2026)

**Причина:** после переименования типа отчёта НКС → НГКС в модели и API ограничение `ck_report_templates_report_type` в PostgreSQL по-прежнему допускало только «Результаты НКС». Добавление шаблона «Результаты НГКС» падало на INSERT.

**Сделано:** миграция `b5c6d7e8f9a0` снимает старый CHECK, переименовывает существующие строки `Результаты НКС` → `Результаты НГКС` и создаёт CHECK с новым значением.

**Не входило / ждёт решения:** —

## 25.12.2026

### Backend / Frontend

#### §227. Объект испытаний: ключ, заморозка имени и тега, исторические чтения (25.12.2026)

**Причина:** пробы и нормы хранили объект испытаний строкой имени, а справочник при удалении и переименовании переставал сходиться с расчётами, протоколами и отчётами.

**Сделано:**

- Проба и норма НД пишут `test_object_id` и снимок наименования. Новая запись только с живым объектом; старую с тем же ключом можно сохранить после удаления.
- Использованные наименование и тег нельзя менять. Тег уникален среди живых объектов. Имя и тег удалённого использованного объекта заняты.
- Методы, протоколы и нормы НД читают объект по ключу, включая удалённые. Протокол хранит снимок аббревиатуры. Расчёт проверяет соответствие метода объекту пробы.
- Формы переведены на ключ. На форме справочника, при удалении и в фильтрах есть подсказки и пометка «удалён из справочника».
- Миграция `c6d7e8f9a0b1`. Применение `alembic upgrade` в этой задаче не выполнялось.

**Не входило / ждёт решения:** применить миграцию `c6d7e8f9a0b1` на рабочей базе.

### Frontend

#### §228. Кнопка «Повторить вход»: читаемый текст в disabled (25.12.2026)

**Причина:** на странице отказа в доступе после нажатия «Повторить вход» кнопка становилась disabled. Ant Design красит фон в `#f5f5f5`, а общее правило `Button.css` оставляло белый текст у любой primary solid. Кнопка выглядела пустой.

**Сделано:** белый текст primary solid действует только в активном состоянии. У disabled primary текст `rgba(0, 0, 0, 0.65)`, как `colorTextDisabled` в теме.

**Не входило / ждёт решения:** —

#### §229. Модалка привязки объектов испытаний: поле не выходит за край (25.12.2026)

**Причина:** в модалке привязки объектов к филиалу блок поля был без ширины. `body-content` центрирует детей, поэтому длинное название объекта растягивало Select шире окна.

**Сделано:** поле занимает ширину модалки; длинные названия в теге и в списке обрезаются внутри Select.

**Не входило / ждёт решения:** —

#### §230. УМТСиК: повторный вход больше не зависает на «нет подразделений» (25.12.2026)

**Причина:** у лаборатории без подразделений, но с методами, экран сразу показывал «В лаборатории нет подразделений», пока проверялось наличие методов. При повторном открытии подразделения и методы уже были в кэше: автопереход на `/admin/laboratory/:id` и запись `?viewMode=departments&laboratoryId=` попадали в один коммит, и `setSearchParams(..., { replace: true })` возвращал пустой экран.

**Сделано:** пока неизвестно, есть ли методы, и пока идёт автопереход, показывается загрузка. После решения уйти на методы синхронизация URL пропускается, переход делается через `replace`. Лаборатория без подразделений и без методов по-прежнему открывает пустой экран.

**Не входило / ждёт решения:** —

