import SwiftUI

struct LoginView: View {
    @EnvironmentObject var state: AppState

    var body: some View {
        VStack(spacing: 18) {
            Image("wiqayah-logo")
                .resizable()
                .scaledToFit()
                .frame(width: 120, height: 120)
                .padding(.top, 32)

            Text("Wiqayah — Citizen")
                .font(.system(size: 22, weight: .semibold))
                .padding(.bottom, 4)

            Text("تسجيل الدخول الآمن (OIDC + PKCE) لربط حسابك بسحابة وقاية وتمكين Explorer ورفع المساهمات.")
                .multilineTextAlignment(.center)
                .font(.footnote)
                .foregroundStyle(.secondary)
                .padding(.horizontal)

            if state.auth.tokens == nil {
                Button {
                    state.auth.login()
                } label: {
                    HStack {
                        Image(systemName: "key.fill")
                        Text("تسجيل الدخول بحساب وقاية")
                    }
                    .frame(maxWidth: .infinity)
                }
                .buttonStyle(.borderedProminent)
                .padding(.horizontal)

                Text("نطاق الصلاحيات: openid, profile, email, offline_access")
                    .font(.caption2)
                    .foregroundStyle(.secondary)
            } else {
                VStack(spacing: 8) {
                    Text("تم تسجيل الدخول").font(.headline)
                    Button(role: .destructive) {
                        state.auth.logout()
                    } label: {
                        Label("تسجيل الخروج", systemImage: "rectangle.portrait.and.arrow.right")
                    }
                }
                .padding(.horizontal)
            }

            Spacer()
            Text("بالدخول، فأنت توافق على سياسة الخصوصية وميثاق المجتمع.")
                .font(.caption2).foregroundStyle(.secondary).padding(.bottom, 16)
        }
        .navigationTitle("الحساب")
    }
}
