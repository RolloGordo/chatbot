-- Búsqueda semántica (pgvector, distancia coseno) para políticas y ejemplos de referencia.
create index if not exists policies_embedding_idx on policies using hnsw (embedding vector_cosine_ops);
create index if not exists kb_examples_embedding_idx on kb_examples using hnsw (embedding vector_cosine_ops);

create or replace function match_policies(query_embedding vector(384), match_count int default 2)
returns table (slug text, title text, body text, similarity float)
language sql stable
set search_path = public
as $$
  select slug, title, body, 1 - (embedding <=> query_embedding) as similarity
  from policies
  where embedding is not null
  order by embedding <=> query_embedding
  limit match_count;
$$;

create or replace function match_examples(query_embedding vector(384), filter_intent text default null,
                                          match_count int default 2)
returns table (id text, intent text, instruction text, response text, similarity float)
language sql stable
set search_path = public
as $$
  select id, intent, instruction, response, 1 - (embedding <=> query_embedding) as similarity
  from kb_examples
  where embedding is not null and (filter_intent is null or intent = filter_intent)
  order by embedding <=> query_embedding
  limit match_count;
$$;

revoke execute on function match_policies(vector, int) from anon, authenticated;
revoke execute on function match_examples(vector, text, int) from anon, authenticated;
