import Icon from "./Icon.jsx";
const GROUPS = {
  frame_geometry: "Cadre & géométrie",
  tires_wheels: "Roues & pneus",
  drivetrain: "Transmission",
  brakes: "Freinage",
  terrain: "Pratique",
  materials: "Matières",
  comfort: "Confort",
  sizing: "Tailles",
  sporting_usage: "Usage",
  size: "Taille",
  material: "Matière",
  pack_quantity: "Conditionnement",
  resistance: "Résistance",
  other: "Autres",
};

function splitLine(line) {
  const i = line.indexOf(":");
  return i > 0 && i < 60 ? [line.slice(0, i).trim(), line.slice(i + 1).trim()] : [null, line];
}

function List({ items }) {
  return (
    <ul className="list">
      {items.map((x) => (
        <li key={x}>{x}</li>
      ))}
    </ul>
  );
}

function SpecTable({ facts }) {
  const groups = Object.entries(facts?.spec_groups || {})
    .filter(([g, v]) => g !== "maintenance" && v?.length)
    .sort(([a], [b]) => (a === "other") - (b === "other"));
  if (!groups.length) return null;
  return (
    <div className="spec-table">
      {groups.map(([group, lines]) => (
        <table key={group}>
          <caption>{GROUPS[group] || group}</caption>
          <tbody>
            {lines.map((line) => {
              const [k, v] = splitLine(line);
              return (
                <tr key={line}>
                  {k ? <th scope="row">{k}</th> : <th scope="row" aria-hidden="true" />}
                  <td>{v}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      ))}
    </div>
  );
}

// Layout changes with the level: essentials first for newcomers, full spec sheet first for experts.
export default function Description({ t, description, facts, level, easy }) {
  const d = description;
  const pro = level === "professional" && !easy;
  const simple = level === "amateur" || easy;
  const warranty = facts?.warranty_years;

  const benefits = d.main_benefits?.length > 0 && (
    <section className="block">
      <h2><Icon name="gain" /> {t("benefits")}</h2>
      <ul className={simple ? "cards" : "list"}>
        {(easy ? d.main_benefits.slice(0, 3) : d.main_benefits).map((b) => (
          <li key={b} className={simple ? "card" : undefined}>{b}</li>
        ))}
      </ul>
    </section>
  );
  const technical = d.technical_highlights?.length > 0 && (
    <section className="block">
      <h2><Icon name="gauge" /> {t("technical")}</h2>
      <List items={d.technical_highlights} />
    </section>
  );
  const usage = d.usage_advice?.length > 0 && (
    <section className="block">
      <h2><Icon name="user" /> {t("usage")}</h2>
      <List items={easy ? d.usage_advice.slice(0, 2) : d.usage_advice} />
    </section>
  );
  const care = d.maintenance_advice?.length > 0 && (
    <section className="block">
      <h2><Icon name="tool" /> {t("care")}</h2>
      <List items={d.maintenance_advice} />
      {warranty ? (
        <p className="small muted">
          {t("warranty")} : {warranty} {t("years")}
        </p>
      ) : null}
    </section>
  );

  if (pro) {
    return (
      <div className="description description--pro">
        <section className="block block--wide">
          <h2><Icon name="list" /> {t("specs")}</h2>
          <SpecTable facts={facts} />
        </section>
        {technical}
        {care}
        {benefits}
        {usage}
      </div>
    );
  }
  if (simple) {
    return (
      <div className="description description--simple">
        {benefits}
        {usage}
        {!easy && (technical || care) ? (
          <details className="block more">
            <summary>
              {t("technical")} · {t("care")}
            </summary>
            {technical}
            {care}
          </details>
        ) : null}
      </div>
    );
  }
  return (
    <div className="description">
      {benefits}
      {technical}
      {usage}
      {care}
    </div>
  );
}
