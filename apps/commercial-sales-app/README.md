# Commercial Sales Pulse

A Microsoft Fabric App (React and TypeScript) over the `Commercial Sales` semantic model. Every chart is a DAX query that reuses the model's measures through a read-only delegated connector, so the app matches the Power BI report.

Pages: Overview, Geography, Customers and Products, sharing one selection of year, territory group, category and country.

```powershell
npm install
npm test
npx rayfin up
```

Set your workspace and semantic model IDs in `rayfin/rayfin.yml` and `src/App.tsx` before deploying. Built from the Microsoft Fabric Apps data app template, see [LICENSE](LICENSE).
