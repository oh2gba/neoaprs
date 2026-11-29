// This translation has not yet been reviewed by a native-speaking ham; corrections are welcome.
import type { digipeater as source } from "@/i18n/en/digipeater";
import type { Message } from "@/i18n/message";

export const digipeater: Record<keyof typeof source, Message> = {
  "digipeater.sender_path": "送信局に伝える経路",
  "digipeater.log.title": "中継と受け渡し",
  "digipeater.log.empty": "まだ中継も受け渡しもありません。",
  "digipeater.log.time": "時刻",
  "digipeater.log.source": "局",
  "digipeater.log.radios": "無線機",
  "digipeater.log.radios_value": "{heard} → {sent}",
  "digipeater.log.path_in": "受信した経路",
  "digipeater.log.path_out": "送信した経路",
  "digipeater.reason.trapped": "経路が{hops}ホップを要求: 1回だけ中継し、残りは使用済み",
  "digipeater.reason.internet": "中継せず: インターネットから来たもの",
  "digipeater.reason.duplicate": "中継せず: 同じパケットが{sec}秒前に送信済み",
  "digipeater.reason.position_soon": "中継せず: 前回の位置は{minutes}分前に中継済み (位置の間隔は{every}分)",
  "digipeater.reason.position_still":
    "中継せず: {distance}以上移動しておらず、前回の位置は{minutes}分前に中継済み (静止局は{every}分)",
  "digipeater.reason.kind_soon_weather": "中継せず: 前回の気象レポートは{minutes}分前に中継済み (間隔は{every}分)",
  "digipeater.reason.kind_soon_status": "中継せず: 前回のステータスは{minutes}分前に中継済み (間隔は{every}分)",
  "digipeater.reason.kind_soon_telemetry": "中継せず: 前回のテレメトリは{minutes}分前に中継済み (間隔は{every}分)",
  "digipeater.reason.kind_soon_object": "中継せず: このオブジェクトは{minutes}分前に中継済み (間隔は{every}分)",
  "digipeater.reason.kind_soon_item": "中継せず: このアイテムは{minutes}分前に中継済み (間隔は{every}分)",
  "digipeater.reason.station_full": "中継せず: {call}は当面の割り当てを使い切りました",
  "digipeater.reason.unreadable": "中継せず: 読み取れませんでした",
  "digipeater.reason.query": "中継せず: 問い合わせは受信した局が応答します",
  "digipeater.reason.for_us": "中継せず: この局宛てのメッセージ",
  "digipeater.reason.burst": "中継せず: 無線機は一度に送れる上限まで送信済み",
  "digipeater.reason.budget": "中継せず: 無線機は5分間の中継上限に達していました",
  "digipeater.reason.repeats": "中継せず: 無線機は5分間のデジピート上限に達していました",
  "digipeater.reason.share": "中継せず: この局の5分間のメッセージまたは確認応答の割り当ては送信済み",
  "digipeater.reason.floor": "中継せず: この局のメッセージ以外のパケットが無線機の最小間隔内に送信済み",
  "digipeater.reason.too_long": "中継せず: {bytes}バイト、無線機の上限は{most}",
  "digipeater.reason.busy": "中継せず: 無線機の送信中または混雑が長すぎたか、別のフレームが待機中",
  "digipeater.reason.displaced": "中継せず: ゲートウェイのフレームが先になりました",
  "digipeater.reason.heard_again": "中継せず: 他局のコピーが先に受信されました",
};
