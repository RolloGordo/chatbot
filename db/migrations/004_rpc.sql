-- Funciones transaccionales que usa la API (supabase_repo.py) vía PostgREST /rpc.

CREATE OR REPLACE FUNCTION public.cancel_order_tx(p_order_id uuid, p_fee numeric, p_reason text)
 RETURNS SETOF orders
 LANGUAGE plpgsql
 SET search_path TO 'public'
AS $function$
begin
  return query
    update orders set status = 'cancelado', cancel_fee = p_fee, eta = null
    where id = p_order_id and status in ('pendiente', 'pagado', 'preparando')
    returning *;
  if not found then
    raise exception 'pedido no cancelable';
  end if;
  insert into cancellations (order_id, fee, reason) values (p_order_id, p_fee, p_reason);
end;
$function$;

CREATE OR REPLACE FUNCTION public.create_refund_tx(p_order_id uuid, p_amount numeric, p_reason text)
 RETURNS SETOF refund_requests
 LANGUAGE plpgsql
 SET search_path TO 'public'
AS $function$
begin
  if exists (select 1 from refund_requests where order_id = p_order_id) then
    raise exception 'reembolso ya solicitado';
  end if;
  return query insert into refund_requests (order_id, amount, reason) values (p_order_id, p_amount, p_reason) returning *;
end;
$function$;

CREATE OR REPLACE FUNCTION public.create_order_tx(p_name text, p_email text, p_items jsonb)
 RETURNS text
 LANGUAGE plpgsql
 SET search_path TO 'public'
AS $function$
declare
  v_order orders;
  v_item jsonb;
  v_prod products;
  v_total numeric := 0;
begin
  for v_item in select * from jsonb_array_elements(p_items) loop
    select * into v_prod from products where slug = v_item->>'slug' for update;
    if v_prod is null or v_prod.stock < (v_item->>'qty')::int then
      raise exception 'producto no disponible: %', v_item->>'slug';
    end if;
    v_total := v_total + v_prod.price * (v_item->>'qty')::int;
  end loop;
  insert into orders (customer_name, email, status, total, paid, eta)
    values (p_name, lower(trim(p_email)), 'pagado', v_total, true, (now() + interval '3 days')::date)
    returning * into v_order;
  for v_item in select * from jsonb_array_elements(p_items) loop
    update products set stock = stock - (v_item->>'qty')::int where slug = v_item->>'slug' returning * into v_prod;
    insert into order_items (order_id, product_id, qty, unit_price)
      values (v_order.id, v_prod.id, (v_item->>'qty')::int, v_prod.price);
  end loop;
  return v_order.code;
end;
$function$;
