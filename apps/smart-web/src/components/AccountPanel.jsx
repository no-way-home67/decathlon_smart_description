import { useEffect, useState } from "react";
import { getUserOrders } from "../api.js";
import { money } from "./money.js";

const LEVELS = { beginner: "levelBeginner", intermediate: "levelInter", expert: "levelExpert" };

export default function AccountPanel({ t, user, onLogout, onClose }) {
  const [orders, setOrders] = useState(null);
  useEffect(() => {
    getUserOrders(user.id).then(setOrders).catch(() => setOrders({ items: [], total: 0 }));
  }, [user.id]);
  useEffect(() => {
    const onKey = (e) => e.key === "Escape" && onClose();
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose]);
  return (
    <div className="drawer-wrap" role="presentation" onMouseDown={(e) => e.target === e.currentTarget && onClose()}>
      <aside className="drawer" role="dialog" aria-modal="true" aria-labelledby="acc-title">
        <div className="modal__head">
          <h2 id="acc-title">{t("myAccount")}</h2>
          <button type="button" className="icon-btn" onClick={onClose} aria-label={t("close")}>×</button>
        </div>
        <p className="acc-name">{user.display_name}</p>
        <p className="small muted">
          {t("yourLevel")} : {user.experience_level ? t(LEVELS[user.experience_level]) : t("levelUnknown")}
          {user.sport ? ` · ${user.sport}` : ""}
          {user.goals?.length ? ` · ${user.goals.join(", ")}` : ""}
        </p>
        <h3 className="small-title">{t("myOrders")}</h3>
        {!orders ? (
          <p className="muted">{t("loading")}</p>
        ) : orders.items.length === 0 ? (
          <p className="muted">{t("noOrders")}</p>
        ) : (
          <ul className="cart-lines">
            {orders.items.map((o) => (
              <li key={o.id} className="cart-line cart-line--order">
                <div>
                  <p className="cart-line__name">{o.order_number}</p>
                  <p className="small muted">
                    {new Date(o.created_at).toLocaleDateString()} · {o.items.map((i) => `${i.quantity}× ${i.product_name}`).join(", ")}
                  </p>
                </div>
                <strong>{money(o.total, o.currency)}</strong>
              </li>
            ))}
          </ul>
        )}
        <button type="button" className="btn" onClick={onLogout}>{t("signOut")}</button>
      </aside>
    </div>
  );
}
