-- CompraFácil Trujillo: esquema principal
create extension if not exists vector;
create extension if not exists pgcrypto;

create sequence if not exists order_code_seq start 1013;
create sequence if not exists refund_code_seq start 3001;

create table products (
  id uuid primary key default gen_random_uuid(),
  slug text unique not null,
  name text not null,
  description text not null default '',
  category text not null check (category in ('cocina','limpieza','dormitorio','decoracion')),
  price numeric(10,2) not null check (price > 0),
  stock int not null default 0 check (stock >= 0),
  image_url text not null default ''
);

create table orders (
  id uuid primary key default gen_random_uuid(),
  code text unique not null default ('CF-' || nextval('order_code_seq')),
  customer_name text not null,
  email text not null,
  status text not null check (status in ('pendiente','pagado','preparando','enviado','entregado','cancelado')),
  total numeric(10,2) not null,
  paid boolean not null default false,
  cancel_fee numeric(10,2),
  created_at timestamptz not null default now(),
  shipped_at timestamptz,
  delivered_at timestamptz,
  eta date
);
create index orders_email_idx on orders (lower(email));

create table order_items (
  order_id uuid not null references orders(id) on delete cascade,
  product_id uuid not null references products(id),
  qty int not null check (qty > 0),
  unit_price numeric(10,2) not null,
  primary key (order_id, product_id)
);

create table cancellations (
  id uuid primary key default gen_random_uuid(),
  order_id uuid unique not null references orders(id) on delete cascade,
  fee numeric(10,2) not null,
  reason text not null default '',
  created_at timestamptz not null default now()
);

create table refund_requests (
  id uuid primary key default gen_random_uuid(),
  code text unique not null default ('RF-' || nextval('refund_code_seq')),
  order_id uuid not null references orders(id) on delete cascade,
  amount numeric(10,2) not null,
  status text not null default 'solicitado' check (status in ('solicitado','aprobado','rechazado','reembolsado')),
  reason text not null default '',
  created_at timestamptz not null default now(),
  approved_at timestamptz
);

create table policies (
  id serial primary key,
  slug text unique not null,
  title text not null,
  body text not null,
  embedding vector(384)
);

create table kb_examples (
  id text primary key,
  intent text not null,
  instruction text not null,
  response text not null,
  embedding vector(384)
);
create index kb_examples_intent_idx on kb_examples (intent);

create table conversations (
  id uuid primary key default gen_random_uuid(),
  created_at timestamptz not null default now(),
  user_agent text not null default ''
);

create table messages (
  id uuid primary key default gen_random_uuid(),
  conversation_id uuid not null references conversations(id) on delete cascade,
  role text not null check (role in ('user','assistant')),
  content text not null,
  intent text,
  tool text,
  latency_ms int,
  created_at timestamptz not null default now()
);
create index messages_conversation_idx on messages (conversation_id, created_at);

create table feedback (
  message_id uuid primary key references messages(id) on delete cascade,
  rating smallint not null check (rating in (-1, 1)),
  comment text not null default '',
  created_at timestamptz not null default now()
);

-- Solo el backend (service role) accede: RLS activado y sin políticas para anon/authenticated.
alter table products enable row level security;
alter table orders enable row level security;
alter table order_items enable row level security;
alter table cancellations enable row level security;
alter table refund_requests enable row level security;
alter table policies enable row level security;
alter table kb_examples enable row level security;
alter table conversations enable row level security;
alter table messages enable row level security;
alter table feedback enable row level security;
