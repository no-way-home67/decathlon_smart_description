import { useState } from "react";
import ProductSelector from "./components/ProductSelector";
import ProductPage from "./features/product/ProductPage";
import { products, type ProductId } from "./data/products";

function App() {
  const [selectedProductId, setSelectedProductId] =
    useState<ProductId>("socks");
  const [isFocusMode, setIsFocusMode] = useState(false);
  const selectedProduct = products.find(
    (product) => product.id === selectedProductId,
  );

  if (!selectedProduct) {
    throw new Error(`Unknown product: ${selectedProductId}`);
  }

  return (
    <div className={`app-shell${isFocusMode ? " app-shell--focus" : ""}`}>
      <header className="site-header">
        <a className="wordmark" href="#main" aria-label="Decathlon, accueil">
          DECATHLON<span>.</span>
        </a>
        <p className="header-note">La bonne info, au bon rythme.</p>
        <button
          className="focus-toggle"
          type="button"
          aria-pressed={isFocusMode}
          onClick={() => setIsFocusMode((enabled) => !enabled)}
        >
          <span aria-hidden="true">{isFocusMode ? "Aa" : "◉"}</span>
          {isFocusMode ? "Quitter la lecture simple" : "Lecture simple"}
        </button>
      </header>

      <main id="main">
        <section className="intro" aria-labelledby="page-title">
          <p className="eyebrow">NUIT DE L'INFO · DÉFI DECATHLON</p>
          <h1 id="page-title">
            Un produit.
            <br />
            <span>Mille façons de le vivre.</span>
          </h1>
          <p className="intro-copy">
            Une bonne description ne devrait jamais ressembler à une autre.
            Choisissez un équipement et voyez l'expérience se transformer.
          </p>
        </section>

        <ProductSelector
          products={products}
          selectedProductId={selectedProductId}
          onSelect={setSelectedProductId}
        />

        <ProductPage
          key={selectedProduct.id}
          product={selectedProduct}
          isFocusMode={isFocusMode}
        />
      </main>

      <footer className="site-footer">
        <span>Fait pour celles et ceux qui bougent.</span>
        <span>Défi Smart Description · 2026</span>
      </footer>
    </div>
  );
}

export default App;
