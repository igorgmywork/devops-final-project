import os
import boto3
from botocore.exceptions import BotoCoreError, ClientError
from flask import Flask, render_template_string, abort

app = Flask(__name__)

# --- Config ---
REGION = os.getenv("AWS_REGION", "us-east-1")
AWS_ACCESS_KEY = os.getenv("AWS_ACCESS_KEY_ID")
AWS_SECRET_KEY = os.getenv("AWS_SECRET_ACCESS_KEY")

# --- Session / Clients ---
# Use env vars if provided; otherwise rely on instance role
if AWS_ACCESS_KEY and AWS_SECRET_KEY:
    session = boto3.Session(
        aws_access_key_id=AWS_ACCESS_KEY,
        aws_secret_access_key=AWS_SECRET_KEY,
        region_name=REGION
    )
else:
    session = boto3.Session(region_name=REGION)

ec2_client = session.client("ec2")
elb_client = session.client("elbv2")

@app.route("/")
def home():
    try:
        # EC2 Instances (paginate)
        instance_data = []
        paginator = ec2_client.get_paginator("describe_instances")
        for page in paginator.paginate():
            for reservation in page.get("Reservations", []):
                for instance in reservation.get("Instances", []):
                    instance_data.append({
                        "ID": instance.get("InstanceId", "N/A"),
                        "State": instance.get("State", {}).get("Name", "unknown"),
                        "Type": instance.get("InstanceType", "N/A"),
                        "Public IP": instance.get("PublicIpAddress", "N/A")
                    })

        # VPCs
        vpcs_resp = ec2_client.describe_vpcs()
        vpc_data = [
            {"VPC ID": vpc.get("VpcId", "N/A"), "CIDR": vpc.get("CidrBlock", "N/A")}
            for vpc in vpcs_resp.get("Vpcs", [])
        ]

        # Load Balancers (ALB/NLB) (paginate)
        lb_data = []
        lb_paginator = elb_client.get_paginator("describe_load_balancers")
        for page in lb_paginator.paginate():
            for lb in page.get("LoadBalancers", []):
                lb_data.append({
                    "LB Name": lb.get("LoadBalancerName", "N/A"),
                    "DNS Name": lb.get("DNSName", "N/A")
                })

        # AMIs owned by the account (paginate)
        ami_data = []
        ami_paginator = ec2_client.get_paginator("describe_images")
        for page in ami_paginator.paginate(Owners=["self"]):
            for ami in page.get("Images", []):
                ami_data.append({
                    "AMI ID": ami.get("ImageId", "N/A"),
                    "Name": ami.get("Name", "N/A")
                })

    except (ClientError, BotoCoreError) as e:
        abort(500, description=f"AWS error: {str(e)}")

    html_template = """
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>AWS Resources Dashboard</title>
        <style>
            body {
                font-family: Arial, sans-serif;
                margin: 20px;
                background-color: #f5f5f5;
            }
            h1 {
                color: #232f3e;
                border-bottom: 2px solid #ff9900;
                padding-bottom: 10px;
            }
            table {
                width: 100%;
                border-collapse: collapse;
                margin-bottom: 30px;
                background-color: white;
                box-shadow: 0 2px 4px rgba(0,0,0,0.1);
            }
            th {
                background-color: #232f3e;
                color: white;
                padding: 12px;
                text-align: left;
            }
            td {
                padding: 10px;
                border-bottom: 1px solid #ddd;
            }
            tr:hover {
                background-color: #f9f9f9;
            }
            .no-data {
                text-align: center;
                color: #666;
                font-style: italic;
            }
        </style>
    </head>
    <body>
        <h1>EC2 Instances</h1>
        {% if instance_data %}
        <table>
            <tr><th>ID</th><th>State</th><th>Type</th><th>Public IP</th></tr>
            {% for instance in instance_data %}
            <tr>
                <td>{{ instance['ID'] }}</td>
                <td>{{ instance['State'] }}</td>
                <td>{{ instance['Type'] }}</td>
                <td>{{ instance['Public IP'] }}</td>
            </tr>
            {% endfor %}
        </table>
        {% else %}
        <p class="no-data">No EC2 instances found</p>
        {% endif %}

        <h1>VPCs</h1>
        {% if vpc_data %}
        <table>
            <tr><th>VPC ID</th><th>CIDR</th></tr>
            {% for vpc in vpc_data %}
            <tr>
                <td>{{ vpc['VPC ID'] }}</td>
                <td>{{ vpc['CIDR'] }}</td>
            </tr>
            {% endfor %}
        </table>
        {% else %}
        <p class="no-data">No VPCs found</p>
        {% endif %}

        <h1>Load Balancers</h1>
        {% if lb_data %}
        <table>
            <tr><th>LB Name</th><th>DNS Name</th></tr>
            {% for lb in lb_data %}
            <tr>
                <td>{{ lb['LB Name'] }}</td>
                <td>{{ lb['DNS Name'] }}</td>
            </tr>
            {% endfor %}
        </table>
        {% else %}
        <p class="no-data">No load balancers found</p>
        {% endif %}

        <h1>AMIs (Account-Owned)</h1>
        {% if ami_data %}
        <table>
            <tr><th>AMI ID</th><th>Name</th></tr>
            {% for ami in ami_data %}
            <tr>
                <td>{{ ami['AMI ID'] }}</td>
                <td>{{ ami['Name'] }}</td>
            </tr>
            {% endfor %}
        </table>
        {% else %}
        <p class="no-data">No AMIs found</p>
        {% endif %}
    </body>
    </html>
    """
    return render_template_string(
        html_template,
        instance_data=instance_data,
        vpc_data=vpc_data,
        lb_data=lb_data,
        ami_data=ami_data
    )

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5001, debug=False)