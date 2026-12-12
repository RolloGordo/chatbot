# Evaluación (183 consultas del split de prueba)

| Configuración | ROUGE-L | BERTScore | Fidelidad (1-5) | Siguiente paso (1-5) | Datos correctos | Latencia p50 (s) |
|---|---|---|---|---|---|---|
| Qwen3-4B base | 0.32 | 0.75 | 4.55 | 4.83 | 99 % | 1.3 |
| Base + 2 ejemplos Bitext | 0.53 | 0.82 | 4.8 | 4.91 | 99 % | 1.59 |
| Ajustado QLoRA | 0.45 | 0.8 | 4.51 | 4.7 | 99 % | 1.1 |

## Ejemplos lado a lado

**Cliente (review):** tengo que dejar una reseña de un producto, me ayudan

- *Qwen3-4B base:* ¡Claro que sí! ¿De qué producto sería la reseña? Me cuentas un poco más y te ayudo a redactar algo claro, sincero y útil para otros compradores. 😊
- *Base + 2 ejemplos Bitext:* ¡Claro que sí! Por este chat no podemos ayudarte a dejar una reseña directamente, pero puedes hacerlo en la web: ingresa a **comprafacil.pe**, ve a **"Mis pedidos"** y allí podrás dejar tu opinión sobre el producto. Si necesitas ayuda para acceder o encontrar tu pedido, te recomiendo contactarnos al **(044) 555-0123** o por correo a **soporte@comprafacil.pe**, de lunes a sábado de 9:00 a 19:00. ¡Estamos para ayudarte! 😊
- *Ajustado QLoRA:* ¡Claro que sí! Para dejar una reseña, necesito que me digas el nombre del producto y tu experiencia con él. Así puedo ayudarte mejor. ¿Me das esos datos?
- *Referencia:* ¡Claro que sí! Para dejar tu reseña, necesitamos que nos digas el código CF del pedido y el nombre del producto. Así podemos ayudarte a enviar tu opinión. Recuerda que solo puedes dejar reseñas de productos que ya hayas recibido. Si necesitas más ayuda, puedes contactarnos al (044) 555-0123 o por correo a soporte@comprafacil.pe, de lunes a sábado de 9:00 a 19:00.

**Cliente (delivery_period):** ¿cuándo llega mi pedido?

- *Qwen3-4B base:* Para saber cuándo llega tu pedido, necesito tu código de pedido (por ejemplo, CF-1234) o tu correo electrónico. Así puedo consultarte el estado y la estimación de entrega. ¿Puedes compartirme esos datos? 😊
- *Base + 2 ejemplos Bitext:* ¡Hola! Para saber cuándo llega tu pedido, necesito que me compartas el **código de pedido** (que tiene la forma CF-1234) o tu correo electrónico. Con eso puedo revisar el estado y darte una estimación de entrega. ¿Me puedes dar alguno de esos datos?
- *Ajustado QLoRA:* Hola, para ayudarte con el estado de tu pedido, necesito que me compartas el número de pedido o el código de seguimiento. Así puedo verificar el estado de tu pedido. ¿Podrías compartirme el número de pedido o el código de seguimiento?
- *Referencia:* Hola, para saber cuándo llega tu pedido, necesito que me digas el código del pedido y tu correo electrónico. Así puedo revisar el estado de entrega en nuestra plataforma. Recuerda que solo puedes consultar tu pedido en "Mis pedidos" en la web. Si necesitas ayuda adicional, te puedo atender por teléfono al (044) 555-0123 o por correo a soporte@comprafacil.pe, de lunes a sábado de 9:00 a 19:00. ¿Me das tu código de pedido y correo?

**Cliente (payment_issue):** necesito ayuda para notificar un error en el pago

- *Qwen3-4B base:* Claro, ¿puedes compartirme el código de tu pedido (por ejemplo, CF-1234) y tu correo electrónico registrado? Así puedo verificar si hay un error en el pago y darte los pasos a seguir. Si ya lo tienes, avísame para ayudarte con más detalle. 😊
- *Base + 2 ejemplos Bitext:* Hola, lamento que hayas tenido un error en el pago. Por este canal no puedo gestionar detalles de pagos, pero te puedo ayudar a contactar directamente con nuestro equipo de atención al cliente. Llámanos al (044) 555-0123 o envíanos un correo a soporte@comprafacil.pe, de lunes a sábado de 9:00 a 19:00. Allí podrán revisar tu caso y ayudarte con más detalle. ¡Gracias por tu paciencia!
- *Ajustado QLoRA:* Hola, gracias por avisar. Para ayudarte mejor, ¿podrías compartirme el código del pedido y el correo que usaste para el pago? Así puedo verificar el estado del pedido.
- *Referencia:* Hola, si tienes un problema con tu pago, por favor contáctanos al (044) 555-0123 o envíanos un correo a soporte@comprafacil.pe, de lunes a sábado de 9:00 a 19:00. Así podemos ayudarte a resolverlo. ¿Podrías decirme el código CF de tu pedido para revisarlo?

**Cliente (change_order):** quiero agregar algunos artículos al pedido CF-4942

- *Qwen3-4B base:* Lo siento, no podemos modificar ni agregar artículos a un pedido ya realizado. Para hacer cambios, debes contactarnos antes de que se procese el pedido.  

Si aún no has confirmado tu pedido CF-4942, puedes revisarlo en "Mis pedidos" en [comprafacil.pe](https://comprafacil.pe) y hacer los ajustes antes de finalizar.  

Si ya pasó el plazo, te recomendamos crear un nuevo pedido.  

¿Deseas que te ayude a ver el catálogo o buscar algún artículo específico? 😊  

O si necesitas ayuda, puedes llamarnos al (044) 555-0123 o escribir a soporte@comprafacil.pe.
- *Base + 2 ejemplos Bitext:* Hola, por este chat no podemos modificar ni agregar artículos a un pedido ya realizado. Para hacer cambios en tu pedido CF-4942, te recomendamos contactar directamente a nuestro equipo de atención al cliente al (044) 555-0123 o por correo a soporte@comprafacil.pe, de lunes a sábado de 9:00 a 19:00. Allí podrán revisar tu pedido y ayudarte con el proceso. ¡Gracias por tu comprensión!
- *Ajustado QLoRA:* Hola, gracias por contactarnos. Lamentablemente, por este chat no podemos modificar pedidos ya confirmados. Si necesitas agregar artículos, te recomiendo contactar directamente con nuestro equipo de atención al cliente. Puedes llamarnos al (044) 555-0123 o escribir a soporte@comprafacil.pe. Estamos disponibles de lunes a sábado de 9:00 a 19:00. ¡Gracias por tu comprensión!
- *Referencia:* Hola, por este chat no puedo agregar artículos a tu pedido. Para ayudarte con eso, te recomiendo contactar directamente con atención humana al (044) 555-0123 o por correo a soporte@comprafacil.pe, de lunes a sábado de 9:00 a 19:00. Así podrán revisar tu pedido CF-4942 y gestionar los cambios. ¡Saludos!

**Cliente (set_up_shipping_address):** necesito poner una dirección de entrega, me ayudan

- *Qwen3-4B base:* ¡Claro que sí! Para ayudarte a poner una dirección de entrega, necesito que me digas tu **código de pedido** (por ejemplo, CF-1234) y tu **dirección completa** con departamento, provincia, distrito, número y referencia.  

Una vez tenga esos datos, te confirmo si se puede actualizar y te doy el siguiente paso. ¿Puedes compartirlos? 😊
- *Base + 2 ejemplos Bitext:* Hola, entiendo que necesitas poner una dirección de entrega. Por este chat no puedo ayudarte a configurarla directamente, porque no tenemos acceso a cuentas ni a la plataforma para modificar direcciones.  

Te recomiendo que ingreses a [comprafacil.pe](https://comprafacil.pe), ingrese con tu correo y vea tu pedido en "Mis pedidos". Allí podrás ver y actualizar tu dirección de entrega.  

Si necesitas ayuda para encontrar tu código de pedido o correo, dime y te ayudo. ¿Te gustaría que te guíe paso a paso? 😊
- *Ajustado QLoRA:* Claro, con gusto te ayudo. Para gestionar tu dirección de entrega, necesito que me indiques tu código de pedido y tu correo electrónico. Así puedo verificar tu información y ayudarte mejor. ¿Podrías compartir esos datos?
- *Referencia:* Claro, para cambiar la dirección de entrega necesitas contactar directamente con nuestro equipo de atención humana. Puedes llamarnos al (044) 555-0123 o escribirnos a soporte@comprafacil.pe, de lunes a sábado de 9:00 a 19:00. Por este chat no podemos gestionar cambios de dirección. ¿Te gustaría que te ayude a contactarlos con un detalle de tu caso?

**Cliente (delivery_options):** ¿dónde puedo ver las opciones de envío que ofrecen?

- *Qwen3-4B base:* Las opciones de envío las puedes ver durante el proceso de compra, en la página de carrito. Al finalizar el pago, te aparecerán los tiempos y costos según tu ubicación en Trujillo. Si ya compraste, puedes revisar tus pedidos en "Mis pedidos" en la web. ¿Te gustaría que te ayude a buscar un producto específico o revisar tu último pedido? 😊
- *Base + 2 ejemplos Bitext:* ¡Claro! Para ver las opciones de envío, ingresa a nuestra web **comprafacil.pe**, selecciona el producto que deseas y en la página del producto verás las opciones disponibles: Envío estándar, Envío exprés o Recogida en tienda.

Si ya tienes un pedido, puedes revisar las opciones en **"Mis pedidos"** con tu código de pedido (CF-XXXX) y correo electrónico.  

¿Te gustaría que te ayude a revisar tu código de pedido o necesitas más detalles? 😊
- *Ajustado QLoRA:* Hola, para ver las opciones de envío que ofrecemos, puedes revisar la página de "Mis pedidos" en nuestra web. Si necesitas ayuda con eso, puedo orientarte mejor.
- *Referencia:* Hola, para ver las opciones de envío que tenemos, puedes revisar tu pedido en la sección "Mis pedidos" de nuestra web comprafacil.pe. Allí verás los detalles de entrega según tu código de pedido. Si necesitas más ayuda, te recomiendo contactarnos al (044) 555-0123 o por correo a soporte@comprafacil.pe, de lunes a sábado de 9:00 a 19:00. Estamos para ayudarte con gusto.
