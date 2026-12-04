import { useEffect, useRef, useState } from "react";
import { login, register } from "../api.js";

const GOALS = ["comfort", "adventure", "bikepacking", "performance", "competition", "progress"];
const GOAL_LABELS = {
  fr: { comfort: "Confort", adventure: "Aventure", bikepacking: "Bikepacking", performance: "Performance", competition: "Compétition", progress: "Progresser" },
  en: { comfort: "Comfort", adventure: "Adventure", bikepacking: "Bikepacking", performance: "Performance", competition: "Racing", progress: "Improve" },
};

export default function AccountModal({ t, lang, onClose, onAuth }) {
  const [mode, setMode] = useState("login");
  const [form, setForm] = useState({
    first_name: "", last_name: "", email: "", password: "", experience_level: "", sport: "cycling",
    goals: [], simplified_reading: false, audio_descriptions: false, text_scale: "default",
  });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const dialog = useRef(null);
  const set = (k, v) => setForm((f) => ({ ...f, [k]: v }));

  useEffect(() => {
    const el = dialog.current;
    el?.querySelector("input")?.focus();
    const onKey = (e) => e.key === "Escape" && onClose();
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [mode, onClose]);

  const submit = async (e) => {
    e.preventDefault();
    setError("");
    setBusy(true);
    try {
      const res =
        mode === "login"
          ? await login(form.email.trim(), form.password)
          : await register({
              first_name: form.first_name.trim(),
              last_name: form.last_name.trim(),
              email: form.email.trim(),
              password: form.password,
              preferred_language: lang,
              experience_level: form.experience_level || null,
              sport: form.sport || null,
              goals: form.goals,
              interests: form.sport ? [form.sport] : [],
              accessibility: {
                simplified_reading: form.simplified_reading,
                audio_descriptions: form.audio_descriptions,
                text_scale: form.text_scale,
              },
            });
      onAuth(res);
    } catch (err) {
      setError(err.status === 401 ? t("badLogin") : err.status === 409 ? t("emailTaken") : err.status === 422 ? t("checkFields") : err.message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="modal" role="presentation" onMouseDown={(e) => e.target === e.currentTarget && onClose()}>
      <div className="modal__box" role="dialog" aria-modal="true" aria-labelledby="account-title" ref={dialog}>
        <div className="modal__head">
          <h2 id="account-title">{mode === "login" ? t("signIn") : t("createAccount")}</h2>
          <button type="button" className="icon-btn" onClick={onClose} aria-label={t("close")}>×</button>
        </div>
        <div className="segmented segmented--full" role="tablist">
          <button type="button" role="tab" aria-selected={mode === "login"} className={`seg${mode === "login" ? " seg--on" : ""}`} onClick={() => setMode("login")}>{t("signIn")}</button>
          <button type="button" role="tab" aria-selected={mode === "register"} className={`seg${mode === "register" ? " seg--on" : ""}`} onClick={() => setMode("register")}>{t("createAccount")}</button>
        </div>
        <form className="form" onSubmit={submit}>
          {mode === "register" && (
            <div className="form__row">
              <label className="input">
                <span>{t("firstName")}</span>
                <input required maxLength={80} autoComplete="given-name" value={form.first_name} onChange={(e) => set("first_name", e.target.value)} />
              </label>
              <label className="input">
                <span>{t("lastName")}</span>
                <input required maxLength={80} autoComplete="family-name" value={form.last_name} onChange={(e) => set("last_name", e.target.value)} />
              </label>
            </div>
          )}
          <label className="input">
            <span>{t("email")}</span>
            <input required type="email" autoComplete="email" value={form.email} onChange={(e) => set("email", e.target.value)} />
          </label>
          <label className="input">
            <span>{t("password")}</span>
            <input required type="password" minLength={mode === "register" ? 8 : 1} maxLength={128} autoComplete={mode === "login" ? "current-password" : "new-password"} value={form.password} onChange={(e) => set("password", e.target.value)} />
            {mode === "register" && <small className="muted">{t("passwordHint")}</small>}
          </label>
          {mode === "register" && (
            <>
              <div className="form__row">
                <label className="input">
                  <span>{t("yourLevel")}</span>
                  <select value={form.experience_level} onChange={(e) => set("experience_level", e.target.value)}>
                    <option value="">{t("levelUnknown")}</option>
                    <option value="beginner">{t("levelBeginner")}</option>
                    <option value="intermediate">{t("levelInter")}</option>
                    <option value="expert">{t("levelExpert")}</option>
                  </select>
                </label>
                <label className="input">
                  <span>{t("mainSport")}</span>
                  <select value={form.sport} onChange={(e) => set("sport", e.target.value)}>
                    <option value="cycling">{t("sportCycling")}</option>
                    <option value="tennis">{t("sportTennis")}</option>
                    <option value="running">{t("sportRunning")}</option>
                    <option value="hiking">{t("sportHiking")}</option>
                  </select>
                </label>
              </div>
              <fieldset className="checks">
                <legend>{t("yourGoals")}</legend>
                {GOALS.map((g) => (
                  <label key={g} className="check">
                    <input type="checkbox" checked={form.goals.includes(g)} onChange={(e) => set("goals", e.target.checked ? [...form.goals, g] : form.goals.filter((x) => x !== g))} />
                    {(GOAL_LABELS[lang] || GOAL_LABELS.fr)[g]}
                  </label>
                ))}
              </fieldset>
              <fieldset className="checks">
                <legend>{t("accessibility")}</legend>
                <label className="check">
                  <input type="checkbox" checked={form.simplified_reading} onChange={(e) => set("simplified_reading", e.target.checked)} />
                  {t("easyRead")}
                </label>
                <label className="check">
                  <input type="checkbox" checked={form.audio_descriptions} onChange={(e) => set("audio_descriptions", e.target.checked)} />
                  {t("listen")}
                </label>
                <label className="check">
                  {t("textSize")}
                  <select value={form.text_scale} onChange={(e) => set("text_scale", e.target.value)}>
                    <option value="default">{t("sizeDefault")}</option>
                    <option value="large">{t("sizeLarge")}</option>
                    <option value="extra_large">{t("sizeXL")}</option>
                  </select>
                </label>
              </fieldset>
              <p className="small muted">{t("privacyNote")}</p>
            </>
          )}
          {error && <p className="form__error" role="alert">{error}</p>}
          <button type="submit" className="btn btn--primary" disabled={busy}>
            {busy ? t("loading") : mode === "login" ? t("signIn") : t("createAccount")}
          </button>
        </form>
      </div>
    </div>
  );
}
