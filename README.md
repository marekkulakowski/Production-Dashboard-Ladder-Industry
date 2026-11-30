# Production Dashboard (ladder manufacturing industry)
The solution presented here is a complete production dashboard for a fictional company that manufactures ladders. Drawing on my experience in the ladder manufacturing industry, the production processes presented here are as close as possible to actual, real-world processes. This dashboard analyzes production, maintenance, quality and scrap metrics.

## Business Requirements
The Business_Requirements.mb file contains the business requirements of dashboard users (e.g., department managers).
## Diagrams
The diagrams folder contains the following diagrams:
- Map_Process(BPMN) - This diagram is a map of the production process, focusing specifically on the manufacturing area and the production of ladders from the industrial leaning-ladder family. It has been created in accordance with the BPMN 2.0 notation.
- Data_Flow_Diagram - This diagram presents processes, systems, entities and data stores, as well as the data flow between them. These elements are essential and play a role in the creation and updating of the production dashboard.
- Solution_Architecture_Diagram - This diagram presents the specific applications and systems involved in the process of creating a production dashboard, as well as the simplified data flow between them.
I used draw.io to prepare these diagrams.

<img width="2126" height="799" alt="image" src="https://github.com/user-attachments/assets/27896a54-c344-422f-81c9-e0bae0482cb8" />

## Source files
Input data such as material, BOM, product, and standard time - I created myself. Remaining source files (production_report, scrap_report and downtime_events) used in the dashboard were synthetically generated using python scripts. 
I prepared the scripts using Gemini. Datagenerator.py generates three interrelated tables according to a specific logic (see prompt_datagenerator.txt).Then Make_it_dirty.py simulates errors in source data—such as typos, inconsistent capitalization, and empty rows—that may occur when data is entered by system users. if you want to use the pbix file along with the source files you can change the source folder directory by entering path in the Power Query parameter.

<img width="2539" height="922" alt="image" src="https://github.com/user-attachments/assets/08844372-5352-4328-a5f7-d597e2335c55" />

<img width="786" height="818" alt="image" src="https://github.com/user-attachments/assets/cce15d52-b8f9-4013-8abb-066b80af42c3" />

## Power Query
To correct errors and ensure consistency, the data was modified in Power Query.

<img width="1274" height="833" alt="image" src="https://github.com/user-attachments/assets/3ac48f6f-67ea-4d95-8bcc-584fc32b924e" />

Tables linked by relationships according to the star schema principle

<img width="1294" height="735" alt="image" src="https://github.com/user-attachments/assets/da0a4317-7571-4bef-8891-f7528e48b44c" />

## Power BI
The dashboard contains four sheets with visualizations and one with recommendations.

<img width="1443" height="812" alt="image" src="https://github.com/user-attachments/assets/603c1e03-d195-4011-8e12-a02b3d9f513a" />
<img width="1440" height="810" alt="image" src="https://github.com/user-attachments/assets/dc125b21-a577-45d1-8294-17c1980a8cb0" />
<img width="1437" height="807" alt="image" src="https://github.com/user-attachments/assets/c78c89e2-5146-41c8-8b68-8c61d5508bc3" />
<img width="1438" height="809" alt="image" src="https://github.com/user-attachments/assets/3ffe8d91-1f87-4894-9857-1a0b557e7b5d" />
<img width="1434" height="799" alt="image" src="https://github.com/user-attachments/assets/1b952dba-930c-4f7e-aa09-11f628583020" />


I downloaded the wallpapers used in the project from [Unsplash.com](https://unsplash.com/wallpapers). Special thanks to Ant Rozetsky, Jonathan Borba, Davide Buttani, Aswin Anand and Isaac Smith.
