import { useState } from "react";
import type { ProductExperience } from "../../data/products";

interface ProductPageProps {
  product: ProductExperience;
  isFocusMode: boolean;
}

function ProductPage({ product, isFocusMode }: ProductPageProps) {
  const [selectedModelId, setSelectedModelId] = useState("");
  const [selectedSize, setSelectedSize] = useState("");
  const { data } = product;
  const models = data.models.filter((model) => model.sellableOnline);
  const availableModels = models.length > 0 ? models : data.models;
  const model =
    availableModels.find((item) => item.modelId === selectedModelId) ??
    availableModels[0];

  if (!model) {
    throw new Error(`No product models found for ${data.supermodelId}`);
  }

  const availableSkus = model.skus.filter((sku) => sku.onlineAvailability);
  const skus = availableSkus.length > 0 ? availableSkus : model.skus;
  const sku = skus.find((item) => item.size === selectedSize) ?? skus[0];
  const image = model.medias.images.product[0]?.url;
  const price = sku?.price;
  const benefitList = data.productBenefits.slice(0, 3);
  const isTechnical = product.kind === "technical";
  const productUrl = model.url.startsWith("http")
    ? model.url
    : `https://www.decathlon.fr/${model.url}`;

  return (
    <article
      className={`product-page product-page--${product.kind}`}
      aria-labelledby="product-title"
    >
      <div className="product-art">
        <div className="product-art__topline">
          <span>{product.chapter}</span>
          <span className="product-art__index">
            {isTechnical ? "02" : "01"} / 02
          </span>
        </div>
        {image ? (
          <img
            className="product-art__image"
            src={image}
            alt={model.webLabel}
          />
        ) : (
          <div className="product-art__placeholder" aria-hidden="true">
            {isTechnical ? "GRAVEL" : "ARTENGO"}
          </div>
        )}
        <p className="product-art__caption">
          {isTechnical ? "Prêt à sortir des sentiers battus." : "Le confort dans chaque échange."}
        </p>
        {isTechnical && (
          <span className="product-art__stamp" aria-label="Garantie 2 ans">
            2<span>ANS</span>
          </span>
        )}
      </div>

      <div className="product-details">
        <div className="product-details__meta">
          <span>{data.brandLabel}</span>
          <span className="rating">
            <span aria-hidden="true">★</span> {data.reviews.notation.toFixed(2)}{" "}
            <span className="rating__count">({data.reviews.count} avis)</span>
          </span>
        </div>

        <h2 id="product-title">{data.webLabel}</h2>
        <p className="product-mood">{product.mood}</p>
        <p
          className={`product-description${isFocusMode ? " product-description--short" : ""}`}
        >
          {data.catchline}
        </p>

        {availableModels.length > 1 && (
          <label className="field-label" htmlFor="model-choice">
            Couleur
            <select
              id="model-choice"
              value={model.modelId}
              onChange={(event) => {
                setSelectedModelId(event.target.value);
                setSelectedSize("");
              }}
            >
              {availableModels.map((option) => (
                <option key={option.modelId} value={option.modelId}>
                  {option.webLabel}
                </option>
              ))}
            </select>
          </label>
        )}

        {skus.length > 0 && (
          <fieldset className="size-picker">
            <legend>{isTechnical ? "Taille du cadre" : "Taille"}</legend>
            <div className="size-picker__options">
              {model.skus.map((option) => (
                <button
                  key={option.skuId}
                  className={`size-option${option.size === sku?.size ? " is-selected" : ""}`}
                  type="button"
                  disabled={!option.onlineAvailability && availableSkus.length > 0}
                  aria-pressed={option.size === sku?.size}
                  onClick={() => setSelectedSize(option.size)}
                >
                  {option.size}
                </button>
              ))}
            </div>
          </fieldset>
        )}

        <div className="purchase-row">
          <p className="price">
            {typeof price === "number"
              ? new Intl.NumberFormat("fr-FR", {
                  style: "currency",
                  currency: "EUR",
                }).format(price)
              : "Voir le prix"}
          </p>
          <a
            className="purchase-link"
            href={productUrl}
            target="_blank"
            rel="noreferrer"
          >
            Voir le produit <span aria-hidden="true">↗</span>
          </a>
        </div>

        <section
          className={`benefits${isFocusMode ? " benefits--compact" : ""}`}
          aria-labelledby="benefits-title"
        >
          <div className="section-heading">
            <h3 id="benefits-title">
              {isTechnical ? "La mécanique du plaisir" : "Les détails qui comptent"}
            </h3>
            <span aria-hidden="true">✳</span>
          </div>
          <ul>
            {(isFocusMode ? product.highlights : benefitList.map((item) => item.productBenefitValue)).map(
              (benefit) => (
                <li key={benefit}>
                  <span aria-hidden="true">+</span>
                  {benefit}
                </li>
              ),
            )}
          </ul>
        </section>

        {!isFocusMode && (
          <details className="more-details">
            <summary>Explorer la fiche technique</summary>
            <div className="more-details__content">
              <p>{data.description.replace(/<\/?[^>]+(>|$)/g, "").trim()}</p>
              {data.functionalities.slice(0, 2).map((feature) => (
                <section key={feature.functionalityTitle}>
                  <h4>{feature.functionalityTitle}</h4>
                  <p>{feature.functionalityValue}</p>
                </section>
              ))}
            </div>
          </details>
        )}
      </div>
    </article>
  );
}

export default ProductPage;
