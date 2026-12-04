import Icon from "./Icon.jsx";
export default function SourcesPanel({ t, item }) {
  if (!item || item.challenge_file) return null;
  return (
    <section className="block sources" aria-labelledby="src-title">
      <h2 id="src-title"><Icon name="link" /> {t("sources")}</h2>
      <p className="small muted">
        {t("webData")} · {t("retrievedOn")} {item.retrieved}
        {item.stock_simulated ? ` · ${t("stockSimulated")}` : ""}
        {item.color_hex_is_approximation ? ` · ${t("colour")} : ${t("approxColour")}` : ""}
      </p>
      <ul className="list small">
        {item.sources.map((s) => (
          <li key={s.url}>
            <a href={s.url} target="_blank" rel="noreferrer noopener">{s.title}</a>
          </li>
        ))}
      </ul>
      {item.caveats?.length ? (
        <ul className="list small muted">
          {item.caveats.map((c) => (
            <li key={c}>{c}</li>
          ))}
        </ul>
      ) : null}
    </section>
  );
}
