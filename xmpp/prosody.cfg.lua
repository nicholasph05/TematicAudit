-- Prosody para desarrollo local (sin TLS)
log = { { levels = { min = "info" }, to = "console" } }

modules_enabled = { "roster"; "saslauth"; "disco"; "ping" }

authentication = "internal_hashed"
storage = "internal"
allow_registration = false

-- Solo desarrollo: red interna de Docker, sin certificados
c2s_require_encryption = false
allow_unencrypted_plain_auth = true

VirtualHost "localhost"