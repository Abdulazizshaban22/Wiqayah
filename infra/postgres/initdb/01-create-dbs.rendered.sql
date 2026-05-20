DO $$
BEGIN
  RAISE EXCEPTION 'Wiqayah HIP: production DB init not rendered. Run: set -a; . ./.env.prod; set +a; ./scripts/render_postgres_init.sh';
END $$;
