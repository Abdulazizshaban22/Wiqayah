FROM quay.io/keycloak/keycloak:25.0

# Import realm at first start
COPY realm/wiqayah-realm.json /opt/keycloak/data/import/wiqayah-realm.json

ENV KC_HTTP_RELATIVE_PATH=/auth
ENV KC_HEALTH_ENABLED=true
ENV KC_METRICS_ENABLED=true
ENV KC_HOSTNAME_STRICT=false
ENV KC_PROXY_HEADERS=xforwarded

# Run with realm import. For production, configure KC_DB_* env vars.
ENTRYPOINT ["/opt/keycloak/bin/kc.sh"]
CMD ["start", "--import-realm"]
