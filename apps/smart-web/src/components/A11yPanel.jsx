import { useState } from "react";
import Icon from "./Icon.jsx";

// Accessibility options, placed under the last section (footer) instead of the header.
export default function A11yPanel({ t, a11y, setA11y }) {
  const [open, setOpen] = useState(false);
  const set = (patch) => setA11y((cur) => ({ ...cur, ...patch }));
  return (
    <div className="a11y-foot">
      <button type="button" className={`btn btn--ghost a11y-toggle${open ? " a11y-toggle--on" : ""}`} aria-expanded={open} aria-controls="a11y-panel" onClick={() => setOpen((o) => !o)}>
        <Icon name="access" /> <span className="btn__t">{t("accessibility")}</span>
      </button>
      {open && (
        <div id="a11y-panel" className="a11y-panel" role="region" aria-label={t("accessibility")}>
          <fieldset className="a11y-panel__group">
            <legend>{t("textSize")}</legend>
            {[["default", t("sizeDefault")], ["large", t("sizeLarge")], ["extra_large", t("sizeXL")]].map(([value, label]) => (
              <label key={value} className={`a11y-panel__option${a11y.scale === value ? " a11y-panel__option--on" : ""}`}>
                <input type="radio" name="scale" value={value} checked={a11y.scale === value} onChange={() => set({ scale: value })} />
                <span>{label}</span>
              </label>
            ))}
          </fieldset>
          <label className={`switch a11y-panel__option a11y-panel__switch${a11y.contrast ? " a11y-panel__option--on" : ""}`}>
            <input type="checkbox" checked={a11y.contrast} onChange={(e) => set({ contrast: e.target.checked })} />
            <span>{t("contrast")}</span>
          </label>
          <label className={`switch a11y-panel__option a11y-panel__switch${a11y.easy ? " a11y-panel__option--on" : ""}`}>
            <input type="checkbox" checked={a11y.easy} onChange={(e) => set({ easy: e.target.checked })} />
            <span>{t("easyRead")}</span>
          </label>
          <label className={`switch a11y-panel__option a11y-panel__switch${a11y.reduceMotion ? " a11y-panel__option--on" : ""}`}>
            <input type="checkbox" checked={a11y.reduceMotion} onChange={(e) => set({ reduceMotion: e.target.checked })} />
            <span>{t("reduceMotion")}</span>
          </label>
        </div>
      )}
    </div>
  );
}
