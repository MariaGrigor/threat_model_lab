from pytm import (
    TM, Actor, Server, Datastore, Dataflow,
    Boundary, Data, Classification, DatastoreType
)

tm = TM("Модель угроз интернет-магазина")
tm.description = "Оформление и оплата заказа"

#зоны доверия
internet = Boundary("Интернет")
dmz = Boundary("DMZ")
internal_net = Boundary("Внутренняя сеть")
external_payment = Boundary("Внешний платёжный сервис")

#компоненты системы
customer = Actor("Клиент (браузер)")
customer.inBoundary = internet

web_app = Server("Веб-приложение")
web_app.inBoundary = dmz
web_app.OS = "Linux"
web_app.controls.isHardened = False
web_app.usesSessionTokens = True

api_gateway = Server("API-шлюз")
api_gateway.inBoundary = internal_net

order_service = Server("Сервис заказов")
order_service.inBoundary = internal_net

payment_gateway = Server("Платёжный шлюз")
payment_gateway.inBoundary = external_payment

order_db = Datastore("База данных заказов")
order_db.inBoundary = internal_net
order_db.type = DatastoreType.SQL

session_store = Datastore("Хранилище сессий Redis")
session_store.inBoundary = internal_net

#персональные данные клиентов
order_data = Data(
    name="Персональные данные и сведения о заказах",
    classification=Classification.SENSITIVE,
    isPII=True,
    isStored=True,
    isDestEncryptedAtRest=False
)

#потоки данных
flow1 = Dataflow(customer, web_app, "Оформление заказа")
flow1.protocol = "HTTPS"
flow1.controls.isEncrypted = True

flow2 = Dataflow(web_app, api_gateway, "Вызов бизнес-логики")
flow2.protocol = "HTTPS"
flow2.controls.isEncrypted = True

flow3 = Dataflow(api_gateway, order_service, "Создание заказа")
flow3.protocol = "gRPC"

flow4 = Dataflow(order_service, order_db, "Запись и чтение заказа")
flow4.protocol = "SQL"
flow4.data = order_data

flow5 = Dataflow(order_service, payment_gateway, "Инициирование платежа")
flow5.protocol = "HTTPS"
flow5.controls.isEncrypted = True

flow6 = Dataflow(web_app, session_store, "Проверка сессии")
flow6.protocol = "Redis"

flow7 = Dataflow(payment_gateway, order_service, "Результат оплаты")
flow7.protocol = "HTTPS"
flow7.controls.isEncrypted = True

#протоколы и параметры защиты компонентов
web_app.protocol = "HTTPS"
web_app.controls.isEncrypted = True

api_gateway.protocol = "HTTPS"
api_gateway.controls.isEncrypted = True

order_service.protocol = "gRPC"
order_db.protocol = "SQL"
session_store.protocol = "Redis"

payment_gateway.protocol = "HTTPS"
payment_gateway.controls.isEncrypted = True

#результат оплаты как ответ на запрос платежа
flow7.isResponse = True
flow7.responseTo = flow5

tm.process()