const NAMES = { amateur: "levelAmateur", intermediate: "levelIntermediate", professional: "levelProfessional" };

const SOURCE_TEXT = {
  fr: {
    user_selected: "Le niveau indiqué dans votre compte.",
    rules: "Votre activité récente sur le site.",
    llm: "L'IA a combiné les signaux disponibles.",
    default: "Aucune information sur vous : nous montrons la version la plus accessible. Tout reste consultable plus bas.",
  },
  en: {
    user_selected: "The level set in your account.",
    rules: "Your recent activity on the site.",
    llm: "The AI combined the available signals.",
    default: "We know nothing about you yet, so we show the most accessible version. Everything is still available below.",
  },
};

// Describes how the page was adapted. It never labels the visitor ("you are a beginner").
export default function LevelBadge({ t, lang, level, description, fromCache, personaName }) {
  const name = description.expertise_level_assumed ? t("accessibleDefault") : t(NAMES[description.expertise_level] || "levelAmateur");
  const why = (SOURCE_TEXT[lang] || SOURCE_TEXT.fr)[level?.source] || "";
  const llmReasons = level?.source === "llm" ? level.reasons || [] : [];
  return (
    <div className="level">
      <span className="pill pill--level">
        {t("pageAdapted")} · {name}
        {personaName ? ` · ${personaName}` : ""}
      </span>
      <details className="level__why">
        <summary>{t("whyLevel")}</summary>
        <p>{why}</p>
        {llmReasons.length > 0 && (
          <ul>
            {llmReasons.map((r) => (
              <li key={r}>{r}</li>
            ))}
          </ul>
        )}
        <p className="small muted">
          {description.generated_by === "llm" ? t("writtenByAi") : t("writtenByTemplate")}
          {fromCache ? ` · ${t("fromCache")}` : ""}
        </p>
      </details>
    </div>
  );
}
