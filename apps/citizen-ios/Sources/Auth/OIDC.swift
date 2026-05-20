import Foundation
import AuthenticationServices
import CommonCrypto
import Security

final class OIDCAuth: NSObject, ASWebAuthenticationPresentationContextProviding, ObservableObject {
    struct Tokens: Codable {
        var accessToken: String
        var refreshToken: String?
        var idToken: String?
        var expiresIn: TimeInterval?
        var obtainedAt: Date = .init()
        var isExpired: Bool {
            guard let exp = expiresIn else { return false }
            return Date().timeIntervalSince(obtainedAt) > (exp - 30)
        }
    }

    @Published var tokens: Tokens? { didSet { save() } }
    private let keychain = KeychainHelper(service: "wiqayah.citizen.secure")
    private var session: ASWebAuthenticationSession?
    private let codeVerifier = PKCE.generateCodeVerifier()
    private lazy var codeChallenge = PKCE.codeChallenge(for: codeVerifier)

    override init() {
        super.init()
        self.tokens = load()
    }

    func presentationAnchor(for session: ASWebAuthenticationSession) -> ASPresentationAnchor { ASPresentationAnchor() }

    func login() {
        let authURL = authorizationURL()
        session = ASWebAuthenticationSession(url: authURL, callbackURLScheme: AppConfig.redirectScheme) { [weak self] url, _ in
            guard let self = self else { return }
            if let url = url,
               let code = URLComponents(url: url, resolvingAgainstBaseURL: false)?
                    .queryItems?.first(where: { $0.name == "code" })?.value {
                self.exchangeCodeForToken(code: code) { result in
                    DispatchQueue.main.async {
                        switch result {
                        case .success(let t): self.tokens = t
                        case .failure: self.tokens = nil
                        }
                    }
                }
            }
        }
        session?.prefersEphemeralWebBrowserSession = true
        _ = session?.start()
    }

    func logout() { tokens = nil }

    private func authorizationURL() -> URL {
        let authorize = AppConfig.oidcIssuer.appendingPathComponent("protocol/openid-connect/auth")
        var c = URLComponents(url: authorize, resolvingAgainstBaseURL: false)!
        let redirect = "\(AppConfig.redirectScheme)://\(AppConfig.redirectPath)"
        c.queryItems = [
            .init(name: "client_id", value: AppConfig.oidcClientId),
            .init(name: "response_type", value: "code"),
            .init(name: "redirect_uri", value: redirect),
            .init(name: "scope", value: AppConfig.scopes.joined(separator: " ")),
            .init(name: "code_challenge", value: codeChallenge),
            .init(name: "code_challenge_method", value: "S256")
        ]
        return c.url!
    }

    private func exchangeCodeForToken(code: String, completion: @escaping (Result<Tokens,Error>) -> Void) {
        let tokenURL = AppConfig.oidcIssuer.appendingPathComponent("protocol/openid-connect/token")
        var req = URLRequest(url: tokenURL)
        req.httpMethod = "POST"
        let redirect = "\(AppConfig.redirectScheme)://\(AppConfig.redirectPath)"
        let body = [
            "grant_type": "authorization_code",
            "client_id": AppConfig.oidcClientId,
            "code_verifier": codeVerifier,
            "code": code,
            "redirect_uri": redirect
        ].map { "\($0.key)=\($0.value.addingPercentEncoding(withAllowedCharacters: .urlQueryAllowed)!)" }
         .joined(separator: "&")
        req.httpBody = body.data(using: .utf8)
        req.setValue("application/x-www-form-urlencoded", forHTTPHeaderField: "Content-Type")

        URLSession.shared.dataTask(with: req) { data, resp, err in
            if let err = err { return completion(.failure(err)) }
            guard let data = data else { return completion(.failure(NSError(domain: "no data", code: -1))) }
            do {
                let json = try JSONSerialization.jsonObject(with: data) as? [String: Any]
                let access = json?["access_token"] as? String ?? ""
                let refresh = json?["refresh_token"] as? String
                let idt = json?["id_token"] as? String
                let expires = json?["expires_in"] as? TimeInterval
                completion(.success(Tokens(accessToken: access, refreshToken: refresh, idToken: idt, expiresIn: expires)))
            } catch {
                completion(.failure(error))
            }
        }.resume()
    }
}

// PKCE + Keychain helpers
enum PKCE {
    static func generateCodeVerifier(length: Int = 64) -> String {
        let chars = Array("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-._~")
        var bytes = [UInt8](repeating: 0, count: length)
        _ = SecRandomCopyBytes(kSecRandomDefault, bytes.count, &bytes)
        return String(bytes.map { chars[Int($0) % chars.count] })
    }
    static func codeChallenge(for verifier: String) -> String {
        let data = verifier.data(using: .ascii)!
        var hash = [UInt8](repeating: 0, count: Int(CC_SHA256_DIGEST_LENGTH))
        data.withUnsafeBytes { _ = CC_SHA256($0.baseAddress, CC_LONG(data.count), &hash) }
        let base64 = Data(hash).base64EncodedString()
        return base64.replacingOccurrences(of: "+", with: "-").replacingOccurrences(of: "/", with: "_").replacingOccurrences(of: "=", with: "")
    }
}

final class KeychainHelper {
    private let service: String
    init(service: String) { self.service = service }
    func set(data: Data, forKey key: String) {
        let q: [String: Any] = [kSecClass as String: kSecClassGenericPassword, kSecAttrService as String: service, kSecAttrAccount as String: key, kSecValueData as String: data]
        SecItemDelete(q as CFDictionary); SecItemAdd(q as CFDictionary, nil)
    }
    func getData(key: String) -> Data? {
        let q: [String: Any] = [kSecClass as String: kSecClassGenericPassword, kSecAttrService as String: service, kSecAttrAccount as String: key, kSecReturnData as String: true, kSecMatchLimit as String: kSecMatchLimitOne]
        var item: CFTypeRef?; let st = SecItemCopyMatching(q as CFDictionary, &item); guard st == errSecSuccess else { return nil }
        return item as? Data
    }
    func delete(key: String) {
        let q: [String: Any] = [kSecClass as String: kSecClassGenericPassword, kSecAttrService as String: service, kSecAttrAccount as String: key]
        SecItemDelete(q as CFDictionary)
    }
}
