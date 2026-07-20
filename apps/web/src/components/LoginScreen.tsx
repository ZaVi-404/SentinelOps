import { LockKeyhole, ShieldCheck } from "lucide-react";
import { useState } from "react";
import type { FormEvent } from "react";

export function LoginScreen({
  isLoading,
  error,
  onLogin,
}: {
  isLoading: boolean;
  error: string | null;
  onLogin: (username: string, password: string) => void;
}) {
  const [username, setUsername] = useState("approver-demo");
  const [password, setPassword] = useState("");
  const submit = (event: FormEvent) => {
    event.preventDefault();
    onLogin(username, password);
  };
  return (
    <main className="login-screen">
      <form className="login-panel" onSubmit={submit}>
        <div className="login-icon"><ShieldCheck size={24} /></div>
        <span className="eyebrow">SECURE OPERATIONS ACCESS</span>
        <h1>登录 SentinelOps</h1>
        <p>使用 responder 或 approver 演示账号进入事件工作台。</p>
        <label htmlFor="username">用户名</label>
        <input id="username" autoComplete="username" value={username} onChange={(event) => setUsername(event.target.value)} />
        <label htmlFor="password">密码</label>
        <input id="password" type="password" autoComplete="current-password" value={password} onChange={(event) => setPassword(event.target.value)} />
        {error && <div className="login-error">{error}</div>}
        <button type="submit" disabled={isLoading || !username || password.length < 8}>
          <LockKeyhole size={15} /> {isLoading ? "验证中" : "安全登录"}
        </button>
      </form>
    </main>
  );
}
