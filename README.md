# SDN final
## model architecture

```
Topology:
    h1 (10.0.0.1) ----+
                      |
    h2 (10.0.0.2) ----+---- s1 (P4 Switch with DDoS mitigation)
                      |
    h3 (10.0.0.3) ----+
```
attacker.py
> 一次性傳送大量封包，觸發黑名單機制

client.py
>正常連接的用戶，用來測試黑單情況

ddos_mitigation.p4
>主要的p4實作部分

victim.py
>作為server對象讓所有用戶連接

s1-runtime.json
>rules

topology.py
>網路拓譜

basic_forwarding.p4
>之前拿來debug用的

# 如何運作
在lab2的VM下面運行
編譯並運行
```
make run 
```
成功後就會進到mininet CLI
使用xterm把所有host叫出來
```
xterm h1 h2 h3
```
如果想要用ping來測試，請使用
```
h1 ping -c 3 h2
```
這樣，因為用一般的`h1 ping h2`會送一堆封包讓他掛掉 ~~(我沒處理的bug)~~ ，之後的實驗也會掛:)

接者在h1 h2 h3的視窗進行實驗
h1是normal client，從頭到尾只要用 (10.0.0.2是h2的位置)
```
python3 client.py 10.0.0.2
```
h2是server，只要用
```
python3 server.py
```
h3可以先當作normal client做測試連接性，在h2確認連接後就可以使用attacker.py攻擊
```
python3 attacker.py 10.0.0.2 8080 200
```
8080是port，200是封包數量，預設是100就進行黑單
實驗建議的順序是
run h2 ->test client h1 h3-> h3 attack-> test client h1 h3
原先h2會顯示收到的封包，但h3被封鎖後就看不到來自h3的封包了




# more

如果要debug，要記得刪掉已經建立的檔案和mininet
```
make clean
```
