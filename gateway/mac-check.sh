#!/bin/bash
# 在 Mac 上检查网关。用法：./mac-check.sh http://100.x.y.z:8787
# 令牌从钥匙串（服务名 claude-gateway）读取，不显示，也不放进命令参数。
# 会发两次极小的真实请求，产生少量费用。退出码 0 = 全部通过。
set -u
url="${1:-}"; url="${url%/}"
[[ $url =~ ^https?://[A-Za-z0-9.-]+(:[0-9]+)?$ ]] || { echo '用法：./mac-check.sh http://100.x.y.z:8787'; exit 2; }
host="${url#*://}"; host="${host%%:*}"
model=claude-haiku-5-5
bad=0
pass() { printf '通过    %s\n' "$1"; }
fail() { printf '未通过  %s\n' "$1"; bad=1; }
req() { curl -sS --noproxy '*' -m "${T:-15}" "$@" 2>&1; }
code() { req -o /dev/null -w '%{http_code}' "$@" | tail -c 3; }
expect() { if [[ $2 == "$3" ]]; then pass "$1"; else fail "$1（应为 $3，实际 $2）"; fi; }

if [[ $(req "$url/healthz") == '{"status":"ok"}' ]]; then pass '能连到网关'
else fail '连不到网关：检查 Tailscale 是否连接、是否同一个 tailnet、是否放行 8787'; exit 1; fi
expect '没有令牌会被拒绝' "$(code -d '{}' "$url/v1/messages")" 401
expect '错误令牌会被拒绝' "$(code -H 'Authorization: Bearer cgw_invalid' -d '{}' "$url/v1/messages")" 401
expect '不开放其他路径' "$(code "$url/v1/organizations")" 404

for name in ANTHROPIC_API_KEY ANTHROPIC_AUTH_TOKEN; do
  if [[ -n "${!name:-}" ]]; then fail "环境变量 $name 已设置，会和钥匙串令牌冲突"; else pass "没有设置 $name"; fi
done
if [[ -n "${HTTP_PROXY:-}${http_proxy:-}${HTTPS_PROXY:-}${https_proxy:-}${ALL_PROXY:-}${all_proxy:-}" ]]; then
  case ",${NO_PROXY:-${no_proxy:-}}," in
    *",$host,"*) pass '本机代理已排除网关地址' ;;
    *) fail "设置了代理，但 NO_PROXY 没有包含 $host" ;;
  esac
fi

token="$(security find-generic-password -a "$USER" -s claude-gateway -w 2>/dev/null)" || token=''
if [[ ! $token =~ ^cgw_[0-9a-f]{64}$ ]]; then fail '钥匙串里没有格式正确的令牌'; exit 1; fi
pass '钥匙串里有令牌'
auth() { printf 'header = "Authorization: Bearer %s"\n' "$token"; }
body() { printf '{"model":"%s","max_tokens":200,"stream":%s,"messages":[{"role":"user","content":"Reply with exactly: OK"}]}' "$model" "$1"; }
send() { auth | T=90 req -K - -H 'anthropic-version: 2023-06-01' -H 'content-type: application/json' "$@" "$url/v1/messages"; }

out="$(send -w '\n%{http_code}' -d "$(body false)")"
if [[ ${out##*$'\n'} == 200 && $out == *'"type":"message"'* ]]; then pass '真实请求收到模型回复'
else fail "真实请求失败：$(printf '%s' "$out" | tr '\n' ' ' | cut -c1-300)"; fi
out="$(send -N -d "$(body true)")"
if [[ $out == *'event: message_start'* && $out == *'event: message_stop'* ]]; then pass '流式回复完整'
else fail '流式回复不完整'; fi

if [[ $bad == 0 ]]; then echo '结果：全部通过'; else echo '结果：有未通过的项目'; fi
exit $bad
