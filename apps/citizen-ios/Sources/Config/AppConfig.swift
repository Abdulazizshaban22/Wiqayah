import Foundation

enum AppConfig {
    // ===== OIDC (Production-like placeholders) =====
    // Replace with your real issuer (Keycloak realm URL)
    static let oidcIssuer = URL(string: "https://auth.wiqayah.sa/realms/wiqayah")!
    static let oidcClientId = "wiqayah-citizen-ios"
    static let redirectScheme = "wiqayah"
    static let redirectPath = "oauth-callback"
    static let scopes = ["openid","profile","email","offline_access"]
    static let requireAuth = true // enforce JWT on Explorer mosaic/register

    // ===== STAC + TiTiler/PgSTAC =====
    static let stacBase = URL(string: "https://stac.wiqayah.sa")!
    static let titilerBase = URL(string: "https://tiles.wiqayah.sa")!

    // ===== Mosaic Tiles =====
    static func mosaicURLTemplate(searchId: String, tms: String = "WebMercatorQuad") -> String {
        return "\(titilerBase.absoluteString)/mosaic/\(searchId)/tiles/\(tms)/{z}/{x}/{y}.png"
    }

    // ===== Cesium 3D Tiles =====
    static let cesiumTilesetUrl = URL(string: "https://cdn.wiqayah.sa/tiles/heritage/tileset.json")!
}
