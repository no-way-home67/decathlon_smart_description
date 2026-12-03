import type { ProductExperience, ProductId } from "../data/products";

interface ProductSelectorProps {
  products: ProductExperience[];
  selectedProductId: ProductId;
  onSelect: (id: ProductId) => void;
}

function ProductSelector({
  products,
  selectedProductId,
  onSelect,
}: ProductSelectorProps) {
  return (
    <fieldset className="product-selector">
      <legend>Choisissez votre terrain de jeu</legend>
      <div className="product-selector__options">
        {products.map((product, index) => {
          const isSelected = product.id === selectedProductId;
          return (
            <button
              key={product.id}
              className={`product-choice${isSelected ? " is-selected" : ""}`}
              type="button"
              aria-pressed={isSelected}
              onClick={() => onSelect(product.id)}
            >
              <span className="product-choice__number">
                0{index + 1} <span aria-hidden="true">↗</span>
              </span>
              <span className="product-choice__title">
                {product.selectorLabel}
              </span>
              <span className="product-choice__description">
                {product.selectorDescription}
              </span>
            </button>
          );
        })}
      </div>
    </fieldset>
  );
}

export default ProductSelector;
