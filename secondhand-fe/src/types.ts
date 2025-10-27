export type Listing = {
  id: number;
  title: string;
  description?: string | null;
  price_cents: number;
  is_active: boolean;
  seller_id: number;
  image_url?: string | null;
  created_at: string;
  updated_at?: string | null;
  deactivated_at?: string | null;
  active_conversations?: number; // optional
};

export type NegotiationRow = {
  id: number;
  listing_id: number;
  listing_title: string;
  counterparty_name: string;
  message_count?: number;
  price_cents: number;
};