// src/components/ListingCard.tsx
import React from "react";
import { Listing } from "../types";
import { formatPrice } from "../utils/format";
import { PLACEHOLDER_IMG } from "../constant/placeholders";
import { homeStyles as styles } from "../styles/home";

type Props = { item: Listing; onClick?: () => void };

/** Presentational card for a single listing */
export default function ListingCard({ item, onClick }: Props) {
  const price = formatPrice(item.price_cents);
  const conversations = item.active_conversations ?? 0;
  const image = item.image_url || PLACEHOLDER_IMG;

  return (
    <div
      style={styles.card}
      role="button"
      tabIndex={0}
      onClick={onClick}
      onKeyDown={(e) => e.key === "Enter" && onClick?.()}
    >
      <div style={{ ...styles.cardImg, backgroundImage: `url(${image})` }} />
      <div style={styles.cardBody}>
        <div style={styles.cardTitle} title={item.title}>
          {item.title}
        </div>
        <div style={styles.cardMeta}>
          <span style={styles.badge}>{conversations} in chat</span>
          <span style={styles.price}>{price}</span>
        </div>
      </div>
    </div>
  );
}
